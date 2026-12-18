#!/bin/bash
# Supprime les comptes crees par le test de charge (emails charge-xxxx@test.local).
# Jenkins l'envoie par SSH sur l'entree standard, apres le test Locust en prod.
set -euo pipefail

docker exec covoit-db psql -v ON_ERROR_STOP=1 -U covoit -d covoit -c \
    "DELETE FROM utilisateurs WHERE email LIKE 'charge-%@test.local';"
