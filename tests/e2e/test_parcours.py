import re

from playwright.sync_api import expect

from conftest import connecter, inscrire, prenom_unique


def test_page_accueil(page, base_url):
    page.goto(f"{base_url}/")
    expect(page).to_have_title(re.compile("Accueil"))
    expect(page.get_by_role("heading", name="Bienvenue sur BlaBlaCovoit RT0809")).to_be_visible()
    expect(page.get_by_role("link", name="Créer un compte")).to_be_visible()


def test_inscription_connexion_deconnexion(page, base_url):
    alice = prenom_unique("Alice")
    email = inscrire(page, alice, "passager")
    expect(page).to_have_url(re.compile(r"/connexion\?succes=1"))
    expect(page.get_by_text("Inscription réussie")).to_be_visible()

    connecter(page, email)
    expect(page).to_have_url(re.compile(r"/dashboard"))
    expect(page.get_by_role("heading", name=f"Bonjour {alice} (Passager)")).to_be_visible()
    expect(page.get_by_role("link", name=f"Mon Profil ({alice})")).to_be_visible()

    page.get_by_role("link", name="Se déconnecter").click()
    expect(page.get_by_role("link", name="Se connecter")).to_be_visible()

    # Apres deconnexion, le tableau de bord n'est plus accessible
    page.goto(f"{base_url}/dashboard")
    expect(page).to_have_url(re.compile(r"/connexion$"))


def test_connexion_refusee_avec_mauvais_mot_de_passe(page, base_url):
    bob = prenom_unique("Bob")
    email = inscrire(page, bob, "passager")
    connecter(page, email, "mauvais")
    expect(page.get_by_text("Identifiants invalides")).to_be_visible()


def test_parcours_complet_passager_conducteur(browser, base_url):
    claire = prenom_unique("Claire")
    paul = prenom_unique("Paul")
    # Deux navigateurs independants : un par utilisateur (sessions separees)
    ctx_conducteur = browser.new_context()
    ctx_passager = browser.new_context()
    conducteur = ctx_conducteur.new_page()
    passager = ctx_passager.new_page()

    try:
        email_c = inscrire(conducteur, claire, "conducteur", places=3, zone="Centre-Ville")
        connecter(conducteur, email_c)
        expect(conducteur.get_by_role("heading", name=f"Bonjour {claire} (Conducteur)")).to_be_visible()
        expect(conducteur.locator("#places-restantes")).to_have_text("3")

        # 1. Le passager se signale a la Gare Centrale (zone Centre-Ville)
        email_p = inscrire(passager, paul, "passager")
        connecter(passager, email_p)
        passager.select_option("#pointRdvId", label="Gare Centrale (Centre-Ville)")
        passager.fill("input[name=destination]", "Campus")
        passager.get_by_role("button", name="Signaler ma présence").click()
        expect(passager.get_by_text("Signalement diffuse avec succes")).to_be_visible()
        expect(passager.get_by_role("heading", name="Signalement en cours de diffusion...")).to_be_visible()

        code = passager.locator("#zone-signalement div[style*='letter-spacing']").inner_text().strip()
        assert re.fullmatch(r"\d{4}", code), f"code inattendu : {code!r}"

        # 2. Le conducteur de la meme zone voit l'alerte et saisit le code
        conducteur.reload()
        ligne = conducteur.locator("#alertes-table tr", has_text=paul)
        expect(ligne).to_contain_text("Gare Centrale")
        expect(ligne).to_contain_text("Campus")
        ligne.locator("input[name=codeSecret]").fill(code)
        ligne.get_by_role("button", name="Prendre en charge").click()
        expect(conducteur.get_by_text("Code valide. Trajet demarre avec succes !")).to_be_visible()
        expect(conducteur.locator("#places-restantes")).to_have_text("2")
        expect(conducteur.get_by_text(f"Vous emmenez actuellement {paul} vers Campus")).to_be_visible()

        # 3. Le passager termine le trajet
        passager.goto(f"{base_url}/dashboard")
        passager.get_by_role("button", name="Terminer le trajet").click()
        expect(passager.get_by_text("Trajet termine.")).to_be_visible()

        # 4. Chacun note l'autre
        passager.select_option("select[name=note]", "5")
        passager.get_by_role("button", name="Noter").click()
        expect(passager.get_by_text("Note attribuee avec succes.")).to_be_visible()

        conducteur.goto(f"{base_url}/dashboard")
        expect(conducteur.locator("#places-restantes")).to_have_text("3")
        conducteur.select_option("select[name=note]", "4")
        conducteur.get_by_role("button", name="Noter").click()
        expect(conducteur.get_by_text("Note attribuee avec succes.")).to_be_visible()
        expect(conducteur.get_by_role("heading", name="Note globale : 5.0/5")).to_be_visible()

        passager.goto(f"{base_url}/dashboard")
        expect(passager.get_by_role("heading", name="Note globale : 4.0/5")).to_be_visible()
    finally:
        ctx_conducteur.close()
        ctx_passager.close()


def test_code_secret_incorrect_refuse(browser, base_url):
    zoe = prenom_unique("Zoe")
    marc = prenom_unique("Marc")
    ctx_conducteur = browser.new_context()
    ctx_passager = browser.new_context()
    conducteur = ctx_conducteur.new_page()
    passager = ctx_passager.new_page()

    try:
        email_p = inscrire(passager, zoe, "passager")
        connecter(passager, email_p)
        passager.select_option("#pointRdvId", label="Université Campus Nord (Nord)")
        passager.fill("input[name=destination]", "Gare")
        passager.get_by_role("button", name="Signaler ma présence").click()
        code = passager.locator("#zone-signalement div[style*='letter-spacing']").inner_text().strip()
        faux_code = "0000" if code != "0000" else "1111"

        email_c = inscrire(conducteur, marc, "conducteur", places=2, zone="Nord")
        connecter(conducteur, email_c)
        ligne = conducteur.locator("#alertes-table tr", has_text=zoe)
        ligne.locator("input[name=codeSecret]").fill(faux_code)
        ligne.get_by_role("button", name="Prendre en charge").click()
        expect(conducteur.get_by_text("Code d'identification incorrect.")).to_be_visible()
        expect(conducteur.locator("#places-restantes")).to_have_text("2")
    finally:
        ctx_conducteur.close()
        ctx_passager.close()
