pipeline {
    agent any

    options {
        timestamps()
        disableConcurrentBuilds()
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                // .env is never committed: load it from a Jenkins "Secret file" credential
                withCredentials([file(credentialsId: 'linklens-env', variable: 'ENV_FILE')]) {
                    sh 'cp "$ENV_FILE" .env'
                }
            }
        }

        stage('Lint & Test') {
            steps {
                sh '''
                    docker build -t linklens-test ./backend
                    docker run --rm linklens-test python -m flake8 --max-line-length=120 --select=E9,F .
                    docker run --rm linklens-test python -m pytest -q
                '''
            }
        }

        stage('Build') {
            steps {
                sh 'docker compose build'
            }
        }

        stage('Deploy') {
            steps {
                sh '''
                    docker compose down || true
                    docker compose up -d
                '''
            }
        }

        stage('Health Check') {
            steps {
                sh '''
                    sleep 10
                    for i in 1 2 3 4 5 6; do
                        if curl -fsS http://localhost/api/health; then
                            echo
                            exit 0
                        fi
                        echo "Not ready yet, retrying..."
                        sleep 5
                    done
                    curl -f http://localhost/api/health
                '''
            }
        }

        stage('Smoke Test') {
            steps {
                sh '''
                    EMAIL="ci-$(date +%s)@example.com"
                    PASSWORD="CiPassw0rd-123"

                    curl -fsS -X POST http://localhost/api/auth/register \
                        -H 'Content-Type: application/json' \
                        -d '{"email":"'"$EMAIL"'","password":"'"$PASSWORD"'"}'

                    LOGIN=$(curl -fsS -X POST http://localhost/api/auth/login \
                        -H 'Content-Type: application/json' \
                        -d '{"email":"'"$EMAIL"'","password":"'"$PASSWORD"'"}')
                    TOKEN=$(echo "$LOGIN" | python3 -c 'import sys,json; print(json.load(sys.stdin)["access_token"])')

                    LINK=$(curl -fsS -X POST http://localhost/api/links \
                        -H "Authorization: Bearer $TOKEN" \
                        -H 'Content-Type: application/json' \
                        -d '{"url":"https://example.com"}')
                    SLUG=$(echo "$LINK" | python3 -c 'import sys,json; print(json.load(sys.stdin)["slug"])')

                    CODE=$(curl -s -o /dev/null -w '%{http_code}' http://localhost/r/$SLUG)
                    echo "Redirect status: $CODE"
                    [ "$CODE" = "302" ]

                    curl -fsS -X DELETE http://localhost/api/links/$SLUG \
                        -H "Authorization: Bearer $TOKEN"
                '''
            }
        }
    }

    post {
        success {
            echo 'LinkLens deployed and verified successfully.'
        }
        failure {
            echo 'LinkLens pipeline failed. Check the stage logs above.'
        }
        always {
            sh 'rm -f .env'
        }
    }
}
