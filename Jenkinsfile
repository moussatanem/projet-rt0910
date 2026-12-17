pipeline {
    agent any

    environment {
        REGISTRY = '10.11.15.33:5000'
        IMAGE    = "${REGISTRY}/covoiturage:${BUILD_NUMBER}"
        PREPROD  = '10.11.15.34'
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
                sshagent(['deploy-ssh']) {
                    sh '''
                        ssh moussa@$PREPROD "set -e
                            docker pull $IMAGE
                            docker rm -f covoit-preprod 2>/dev/null || true
                            docker run -d --name covoit-preprod --restart=unless-stopped -p 8080:8080 $IMAGE"
                    '''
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
    }

    post {
        success {
            archiveArtifacts artifacts: 'target/covoiturage.war', fingerprint: true
        }
    }
}
