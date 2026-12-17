import uuid

from locust import HttpUser, between, task

MOT_DE_PASSE = "Test1234!"


class Passager(HttpUser):
    # Chaque utilisateur simule attend 1 a 3 secondes entre deux actions
    wait_time = between(1, 3)

    def on_start(self):
        # La base est en memoire : chaque utilisateur simule cree son compte puis se connecte
        email = f"charge-{uuid.uuid4().hex[:8]}@test.local"
        self.client.post("/covoiturage/inscription", data={
            "nom": "Charge", "prenom": "Locust", "email": email,
            "motDePasse": MOT_DE_PASSE, "role": "passager",
        })
        self.client.post("/covoiturage/connexion", data={
            "email": email, "motDePasse": MOT_DE_PASSE,
        })

    @task(3)
    def tableau_de_bord(self):
        self.client.get("/covoiturage/dashboard")

    @task(3)
    def statut_passager(self):
        # Appel fait toutes les 3 secondes par la page du passager
        self.client.get("/covoiturage/api/statut-passager")

    @task(1)
    def accueil(self):
        self.client.get("/covoiturage/")
