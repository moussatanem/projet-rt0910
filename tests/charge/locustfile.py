import logging
import os
import uuid

from locust import HttpUser, between, events, task

MOT_DE_PASSE = "Test1234!"
# Prefixe des comptes crees par le test : Jenkins les supprime a la fin (deploy/nettoyer-charge.sh)
PREFIXE_EMAIL = "charge-"

# Seuils au-dela desquels le test echoue, modifiables depuis Jenkins
TAUX_ECHEC_MAX = float(os.environ.get("TAUX_ECHEC_MAX", "0"))    # par defaut : aucune erreur toleree
P95_MAX_MS = float(os.environ.get("P95_MAX_MS", "500"))           # 95e centile global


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


@events.quitting.add_listener
def verifier_seuils(environment, **kwargs):
    # Locust n'echoue par defaut que s'il y a au moins une erreur :
    # on fixe ici un taux d'erreur et un temps de reponse maximum.
    stats = environment.stats.total
    if stats.num_requests == 0:
        logging.error("Echec : aucune requete envoyee")
        environment.process_exit_code = 1
    elif stats.fail_ratio > TAUX_ECHEC_MAX:
        logging.error("Echec : %.1f %% de requetes en erreur (max %.1f %%)",
                      stats.fail_ratio * 100, TAUX_ECHEC_MAX * 100)
        environment.process_exit_code = 1
    elif stats.get_response_time_percentile(0.95) > P95_MAX_MS:
        logging.error("Echec : 95e centile a %d ms (max %d ms)",
                      stats.get_response_time_percentile(0.95), P95_MAX_MS)
        environment.process_exit_code = 1
    else:
        logging.info("Seuils respectes : %.2f %% d'erreurs, 95e centile a %d ms",
                     stats.fail_ratio * 100, stats.get_response_time_percentile(0.95))
        environment.process_exit_code = 0
