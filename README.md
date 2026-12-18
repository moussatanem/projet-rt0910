# BlaBlaCovoit : demarche DevOps (RT0910)

Application de covoiturage en Jakarta EE 10 (WildFly, PostgreSQL), integree dans un
pipeline Jenkins : build Maven, tests unitaires, image Docker, deploiement en
preproduction, tests Playwright, validation manuelle, deploiement en production avec
retour arriere, test de charge Locust par paliers.

## Contenu du depot

| Chemin | Role |
|---|---|
| `Jenkinsfile` | Pipeline complet |
| `Dockerfile`, `docker/datasource.cli` | Image WildFly avec le pilote et la datasource PostgreSQL |
| `deploy/deployer.sh` | Deploiement sur la preprod ou la prod (base, application, rotation des images) |
| `deploy/nettoyer-charge.sh` | Suppression des comptes crees par le test de charge |
| `tests/e2e/` | Tests fonctionnels Playwright (pytest) |
| `tests/charge/locustfile.py` | Test de charge Locust par paliers |
| `infra/` | Playbook Ansible qui reinstalle les trois machines (voir `infra/README.md`) |
| `src/test/` | Tests unitaires JUnit 5 et Mockito |

## Machines

| VM | Adresse | Role |
|---|---|---|
| VM1 | 10.11.15.33 | Jenkins, depot Git bare, registre Docker (port 5000) |
| VM2 | 10.11.15.34 | Preproduction : `covoit-preprod` et `covoit-db` |
| VM3 | 10.11.15.35 | Production : `covoit-prod` et `covoit-db` |

Le pipeline se declenche a chaque `git push vm1 main`, grace au hook `post-receive`
du depot de la VM1. L'application est servie sur `http://<VM>:8080/covoiturage/`.

## Build et tests en local

```bash
mvn -B clean package    # compile et lance les 14 tests unitaires
```
