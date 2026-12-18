import logging
import os
import uuid

from locust import HttpUser, LoadTestShape, between, events, task
from locust.runners import WorkerRunner

MOT_DE_PASSE = "Test1234!"
# Prefixe des comptes crees par le test : Jenkins les supprime a la fin (deploy/nettoyer-charge.sh)
PREFIXE_EMAIL = "charge-"

# Montee en charge par paliers, modifiable depuis Jenkins
PALIERS = [int(n) for n in os.environ.get("PALIERS", "50,100,250,500,750,1000").split(",")]
DUREE_PALIER = int(os.environ.get("DUREE_PALIER", "30"))          # secondes par palier
VITESSE = int(os.environ.get("VITESSE", "50"))                    # nouveaux utilisateurs par seconde

# Un palier tient si, pendant ce palier, les deux seuils sont respectes
TAUX_ECHEC_MAX = float(os.environ.get("TAUX_ECHEC_MAX", "0.01"))  # 1 % de requetes en erreur
P95_MAX_MS = int(os.environ.get("P95_MAX_MS", "1000"))            # 95e centile
# Le build echoue si l'application ne tient pas au moins ce nombre d'utilisateurs
CAPACITE_MIN = int(os.environ.get("CAPACITE_MIN", "250"))

# Rempli par la forme de charge, lu a la fin du test
RESULTAT = {"capacite": 0, "palier_casse": None}


class Passager(HttpUser):
    # Chaque utilisateur simule attend 1 a 3 secondes entre deux actions
    wait_time = between(1, 3)

    # Les redirections ne sont pas suivies : une redirection vers /connexion
    # serait sinon comptee comme un succes (code 200 de la page de connexion).

    def on_start(self):
        email = f"{PREFIXE_EMAIL}{uuid.uuid4().hex[:8]}@test.local"

        with self.client.post("/covoiturage/inscription", allow_redirects=False,
                              catch_response=True, data={
                                  "nom": "Charge", "prenom": "Locust", "email": email,
                                  "motDePasse": MOT_DE_PASSE, "role": "passager",
                              }) as r:
            if r.status_code != 302 or "succes=1" not in r.headers.get("Location", ""):
                r.failure(f"inscription refusee (HTTP {r.status_code})")

        with self.client.post("/covoiturage/connexion", allow_redirects=False,
                              catch_response=True, data={"email": email, "motDePasse": MOT_DE_PASSE}) as r:
            if r.status_code != 302 or not r.headers.get("Location", "").endswith("/dashboard"):
                r.failure(f"connexion refusee (HTTP {r.status_code})")

    @task(3)
    def tableau_de_bord(self):
        with self.client.get("/covoiturage/dashboard", allow_redirects=False,
                             catch_response=True) as r:
            if r.status_code == 302:
                r.failure("session perdue : redirection vers /connexion")
            elif r.status_code != 200:
                r.failure(f"HTTP {r.status_code}")

    @task(3)
    def statut_passager(self):
        # Appel fait toutes les 3 secondes par la page du passager
        with self.client.get("/covoiturage/api/statut-passager",
                             catch_response=True) as r:
            if r.status_code == 401:
                r.failure("session perdue : 401")
            elif r.status_code != 200:
                r.failure(f"HTTP {r.status_code}")
            else:
                try:
                    if "enAttente" not in r.json():
                        r.failure("reponse JSON incomplete")
                except ValueError:
                    r.failure("reponse qui n'est pas du JSON")

    @task(1)
    def accueil(self):
        self.client.get("/covoiturage/")


def instantane(stats):
    # Compteurs cumules de Locust a un instant donne (agreges depuis tous les processus)
    return stats.num_requests, stats.num_failures, dict(stats.response_times)


def bilan(avant, apres):
    """Requetes, taux d'erreur et 95e centile entre deux instantanes."""
    requetes = apres[0] - avant[0]
    echecs = apres[1] - avant[1]
    temps = {ms: n - avant[2].get(ms, 0) for ms, n in apres[2].items()}
    total = sum(temps.values())
    p95, cumul = 0, 0
    for ms in sorted(temps):
        cumul += temps[ms]
        if cumul >= 0.95 * total:
            p95 = ms
            break
    return requetes, (echecs / requetes if requetes else 1.0), p95


class MonteeParPaliers(LoadTestShape):
    """Augmente la charge palier par palier et s'arrete au premier palier qui ne tient pas.

    Les erreurs sont comptees sur tout le palier, arrivee des nouveaux utilisateurs comprise.
    Le 95e centile est mesure une fois tous les utilisateurs du palier connectes.
    """

    def __init__(self):
        super().__init__()
        self.palier = -1
        self.debut = None      # instantane au debut du palier
        self.stable = None     # instantane quand tous les utilisateurs du palier sont arrives

    def tick(self):
        stats = self.runner.environment.stats.total
        indice = int(self.get_run_time() // DUREE_PALIER)

        if indice != self.palier:
            if self.palier >= 0 and not self.palier_tient(stats):
                return None
            if indice >= len(PALIERS):
                return None
            self.palier, self.debut, self.stable = indice, instantane(stats), None
            logging.info("Palier %d/%d : %d utilisateurs", indice + 1, len(PALIERS), PALIERS[indice])

        if self.stable is None and self.runner.user_count >= PALIERS[self.palier]:
            self.stable = instantane(stats)
        return PALIERS[self.palier], VITESSE

    def palier_tient(self, stats):
        utilisateurs = PALIERS[self.palier]
        fin = instantane(stats)
        requetes, taux_echec, _ = bilan(self.debut, fin)
        _, _, p95 = bilan(self.stable or self.debut, fin)
        logging.info("Bilan %d utilisateurs : %d requetes, %.2f %% d'erreurs, 95e centile %d ms",
                     utilisateurs, requetes, taux_echec * 100, p95)

        if taux_echec > TAUX_ECHEC_MAX or p95 > P95_MAX_MS:
            RESULTAT["palier_casse"] = utilisateurs
            logging.error("Palier de %d utilisateurs non tenu (max %.1f %% d'erreurs, %d ms)",
                          utilisateurs, TAUX_ECHEC_MAX * 100, P95_MAX_MS)
            return False
        RESULTAT["capacite"] = utilisateurs
        return True


@events.quitting.add_listener
def verdict(environment, **kwargs):
    if isinstance(environment.runner, WorkerRunner):
        return  # seul le processus principal a les statistiques completes

    capacite = RESULTAT["capacite"]
    if RESULTAT["palier_casse"]:
        logging.info("Capacite mesuree : %d utilisateurs (casse a %d)", capacite, RESULTAT["palier_casse"])
    else:
        logging.info("Capacite mesuree : au moins %d utilisateurs (tous les paliers tenus)", capacite)

    if environment.stats.total.num_requests == 0:
        logging.error("Echec : aucune requete envoyee")
        environment.process_exit_code = 1
    elif capacite < CAPACITE_MIN:
        logging.error("Echec : capacite inferieure au minimum de %d utilisateurs", CAPACITE_MIN)
        environment.process_exit_code = 1
    else:
        environment.process_exit_code = 0
