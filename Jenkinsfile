pipeline {
    agent any

    options {
        // Les journaux sont legers, les WAR archives beaucoup moins : on garde 30 builds, 5 WAR
        buildDiscarder(logRotator(numToKeepStr: '30', artifactNumToKeepStr: '5'))
    }

    environment {
        REGISTRY = '10.11.15.33:5000'
        IMAGE    = "${REGISTRY}/covoiturage:${BUILD_NUMBER}"
        PREPROD  = '10.11.15.34'
        PROD     = '10.11.15.35'
        PLAYWRIGHT_IMAGE = 'mcr.microsoft.com/playwright/python:v1.66.0-noble'
    }

    tools {
        jdk 'JDK17'
        maven 'Maven3'
    }

    stages {
        stage('Build') {
            steps {
                sh 'mvn -B clean package -DskipTests'
            }
        }

        stage('Tests unitaires') {
            steps {
                sh 'mvn -B test'
            }
            post {
                always {
                    junit 'target/surefire-reports/*.xml'
                }
            }
        }

        stage('Image Docker') {
            steps {
                sh 'docker build -t $IMAGE .'
                sh 'docker push $IMAGE'
            }
        }

        stage('Deploy preprod') {
            steps {
                // Le mot de passe de la base est ajoute en tete du script envoye sur l'entree standard :
                // il n'apparait ni dans les logs Jenkins ni dans la ligne de commande sur le serveur.
                withCredentials([string(credentialsId: 'db-password-preprod', variable: 'DB_PASSWORD')]) {
                    sshagent(['deploy-ssh']) {
                        sh '''#!/bin/bash
                            set -eo pipefail
                            { printf 'DB_PASSWORD=%q\n' "$DB_PASSWORD"; cat deploy/deployer.sh; } \
                                | ssh moussa@$PREPROD bash -s -- covoit-preprod $IMAGE
                        '''
                    }
                }
                // Attend que WildFly ait deploye l'application (2 minutes max)
                sh '''
                    for i in $(seq 1 60); do
                        code=$(curl -s -o /dev/null -w "%{http_code}" http://$PREPROD:8080/covoiturage/ || true)
                        if [ "$code" = "200" ]; then
                            echo "Preprod OK apres $((i * 2)) s"
                            exit 0
                        fi
                        sleep 2
                    done
                    echo "Preprod injoignable (dernier code HTTP : $code)"
                    exit 1
                '''
            }
        }

        stage('Tests E2E') {
            steps {
                // Playwright et Chromium sont fournis par l'image : rien a installer sur Jenkins.
                // --user : les fichiers produits appartiennent a jenkins et non a root.
                sh '''
                    rm -rf tests/e2e/report.xml tests/e2e/test-results
                    docker run --rm --ipc=host \
                        --user "$(id -u):$(id -g)" -e HOME=/tmp \
                        -v "$WORKSPACE/tests/e2e:/tests" -w /tests \
                        -e BASE_URL=http://$PREPROD:8080/covoiturage \
                        $PLAYWRIGHT_IMAGE \
                        sh -c "pip install -q --user -r requirements.txt && python -m pytest -v --junitxml=report.xml"
                '''
            }
            post {
                always {
                    junit 'tests/e2e/report.xml'
                    archiveArtifacts artifacts: 'tests/e2e/test-results/**', allowEmptyArchive: true
                }
            }
        }

        stage('Deploy prod') {
            options {
                // Sans validation dans les 30 minutes, le build est annule et la prod ne change pas
                timeout(time: 30, unit: 'MINUTES')
            }
            input {
                message "Deployer le build ${BUILD_NUMBER} (valide en preprod) en production ?"
                ok 'Deployer en prod'
            }
            steps {
                withCredentials([string(credentialsId: 'db-password-prod', variable: 'DB_PASSWORD')]) {
                    sshagent(['deploy-ssh']) {
                        sh '''#!/bin/bash
                            # Image actuellement en prod, gardee pour un eventuel retour arriere
                            PREVIOUS=$(ssh moussa@$PROD "docker inspect --format '{{.Config.Image}}' covoit-prod 2>/dev/null" || true)
                            echo "Version en prod avant deploiement : ${PREVIOUS:-aucune}"

                            deployer() {
                                { printf 'DB_PASSWORD=%q\n' "$DB_PASSWORD"; cat deploy/deployer.sh; } \
                                    | ssh moussa@$PROD bash -s -- covoit-prod "$1"
                            }

                            attendre() {
                                for i in $(seq 1 60); do
                                    code=$(curl -s -o /dev/null -w "%{http_code}" http://$PROD:8080/covoiturage/ || true)
                                    if [ "$code" = "200" ]; then
                                        echo "Prod OK apres $((i * 2)) s"
                                        return 0
                                    fi
                                    sleep 2
                                done
                                echo "Prod injoignable (dernier code HTTP : $code)"
                                return 1
                            }

                            # Un echec du deploiement lui-meme (pull rate...) mene aussi au retour arriere :
                            # sinon l'ancien conteneur, toujours en place, ferait croire a un succes.
                            if deployer "$IMAGE" && attendre; then
                                exit 0
                            fi

                            # La nouvelle version ne repond pas : retour a la version precedente
                            if [ -n "$PREVIOUS" ]; then
                                echo "Rollback vers $PREVIOUS"
                                deployer "$PREVIOUS"
                                attendre
                            fi
                            exit 1
                        '''
                    }
                }
            }
        }

        stage('Charge Locust') {
            steps {
                // Montee par paliers de 50 a 1000 utilisateurs, 30 s chacun : le test s'arrete au premier
                // palier qui ne tient pas (plus de 1 % d'erreurs ou 95e centile au-dela de 1 s).
                // L'etape echoue si l'application ne tient pas au moins 250 utilisateurs.
                // --processes -1 : un processus Locust par coeur de la VM1, pour generer 1000 utilisateurs.
                sh '''
                    docker run --rm --user "$(id -u):$(id -g)" \
                        -e PALIERS=50,100,250,500,750,1000 -e DUREE_PALIER=30 -e VITESSE=50 \
                        -e TAUX_ECHEC_MAX=0.01 -e P95_MAX_MS=1000 -e CAPACITE_MIN=250 \
                        -v "$WORKSPACE/tests/charge:/mnt/locust" -w /mnt/locust \
                        locustio/locust:2.48.0 \
                        -f locustfile.py --headless --processes -1 \
                        --host http://$PROD:8080 --html locust-report.html
                '''
            }
            post {
                always {
                    // Supprime les comptes crees par le test, meme s'il a echoue
                    sshagent(['deploy-ssh']) {
                        sh 'ssh moussa@$PROD bash -s < deploy/nettoyer-charge.sh || true'
                    }
                    publishHTML(target: [
                        reportDir: 'tests/charge',
                        reportFiles: 'locust-report.html',
                        reportName: 'Rapport Locust',
                        keepAll: true,
                        alwaysLinkToLastBuild: true,
                        allowMissing: true
                    ])
                }
            }
        }
    }

    post {
        success {
            archiveArtifacts artifacts: 'target/covoiturage.war', fingerprint: true
        }
        always {
            // L'image est dans le registre : la copie locale de la VM1 ne sert plus
            sh 'docker rmi $IMAGE 2>/dev/null || true'
        }
    }
}
