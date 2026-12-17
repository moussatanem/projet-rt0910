import os
import uuid

import pytest

# URL de l'application testee, fournie par Jenkins (preprod)
BASE_URL = os.environ.get("BASE_URL", "http://localhost:8080/covoiturage").rstrip("/")
MOT_DE_PASSE = "Test1234!"


@pytest.fixture(scope="session")
def base_url():
    return BASE_URL


def nouvel_email(prefixe):
    # La base H2 est en memoire : chaque test cree ses propres utilisateurs
    # avec un email unique pour ne pas dependre des tests precedents.
    return f"{prefixe}-{uuid.uuid4().hex[:8]}@test.local"


def inscrire(page, prenom, role, places=None, zone=None):
    email = nouvel_email(prenom.lower())
    page.goto(f"{BASE_URL}/inscription")
    page.fill("input[name=nom]", "Test")
    page.fill("input[name=prenom]", prenom)
    page.fill("input[name=email]", email)
    page.fill("input[name=motDePasse]", MOT_DE_PASSE)
    page.select_option("select[name=role]", role)
    if places is not None:
        page.fill("input[name=placesDisponibles]", str(places))
    if zone is not None:
        page.select_option("select[name=zone]", zone)
    page.click("button[type=submit]")
    return email


def connecter(page, email, mot_de_passe=MOT_DE_PASSE):
    page.goto(f"{BASE_URL}/connexion")
    page.fill("input[name=email]", email)
    page.fill("input[name=motDePasse]", mot_de_passe)
    page.click("button[type=submit]")


def prenom_unique(prenom):
    # Prenom unique : les tests restent independants meme si on les relance
    # plusieurs fois sur la meme instance (les alertes sont filtrees par prenom).
    return f"{prenom}{uuid.uuid4().hex[:4]}"
