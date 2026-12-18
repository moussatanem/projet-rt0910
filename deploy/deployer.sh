#!/bin/bash
# Deploie l'application et sa base PostgreSQL sur un serveur (preprod ou prod).
# Jenkins l'envoie par SSH sur l'entree standard : rien n'est installe sur le serveur.
#
# Usage : deployer.sh <conteneur-app> <image>
# DB_PASSWORD doit etre defini (Jenkins l'ajoute en tete du script, hors ligne de commande).
set -euo pipefail

APP=$1
IMAGE=$2
RESEAU=covoit-net
BASE=covoit-db
VOLUME=covoit-pgdata
IMAGES_GARDEES=3

# 1. Reseau prive : la base n'est joignable que par l'application, aucun port publie
docker network inspect "$RESEAU" >/dev/null 2>&1 || docker network create "$RESEAU"

# 2. Base PostgreSQL : creee au premier deploiement, conservee ensuite (volume nomme)
if [ -z "$(docker ps -q --filter "name=^${BASE}\$")" ]; then
    docker rm -f "$BASE" 2>/dev/null || true
    docker run -d --name "$BASE" --network "$RESEAU" --restart=unless-stopped \
        -e POSTGRES_DB=covoit -e POSTGRES_USER=covoit -e POSTGRES_PASSWORD="$DB_PASSWORD" \
        -v "$VOLUME":/var/lib/postgresql/data \
        postgres:17-alpine
fi

# Attente en TCP : pendant l'initialisation, PostgreSQL n'ecoute que sur sa socket locale
for i in $(seq 1 30); do
    if docker exec "$BASE" pg_isready -q -h 127.0.0.1 -U covoit -d covoit; then
        break
    fi
    [ "$i" = 30 ] && { echo "PostgreSQL ne repond pas"; exit 1; }
    sleep 2
done

# 3. Application
docker pull "$IMAGE"
docker rm -f "$APP" 2>/dev/null || true
docker run -d --name "$APP" --network "$RESEAU" --restart=unless-stopped \
    -p "${APP_PORT:-8080}":8080 \
    -e DB_HOST="$BASE" -e DB_PASSWORD="$DB_PASSWORD" \
    --log-opt max-size=20m --log-opt max-file=3 \
    "$IMAGE"

# 4. Nettoyage : on garde les 3 dernieres versions (l'actuelle et de quoi revenir en arriere)
DEPOT=${IMAGE%:*}
docker images "$DEPOT" --format '{{.Tag}}' | grep -E '^[0-9]+$' | sort -rn \
    | tail -n +$((IMAGES_GARDEES + 1)) \
    | while read -r tag; do
        docker rmi "$DEPOT:$tag" >/dev/null && echo "Image supprimee : $DEPOT:$tag" || true
    done
