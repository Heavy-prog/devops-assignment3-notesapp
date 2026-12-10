pipeline {
    agent any

    environment {
        DOCKER_NETWORK = "assignment3-net"
        DB_CONTAINER = "assignment3-db"
        WEB_CONTAINER = "assignment3-web"
        SELENIUM_CONTAINER = "assignment3-selenium"
        TEST_CONTAINER = "assignment3-tests"
        WEB_IMAGE = "assignment3-web:${BUILD_NUMBER}"
        TEST_IMAGE = "assignment3-tests:${BUILD_NUMBER}"
        APP_PORT = "5000"
        // Workspace path on the Jenkins host, used for docker volume mounts
        HOST_WORKSPACE = "${WORKSPACE}"
    }

    options {
        timestamps()
    }

    stages {
        stage('Stage 1: Code Linting') {
            steps {
                echo '=== Stage 1: Fetching code and running lint checks ==='
                checkout scm
                sh '''
                    python3 --version || true
                    docker --version
                    # Run flake8 linting inside a python container against the app code
                    docker run --rm -v "$HOST_WORKSPACE/app":/app -w /app python:3.12-slim \
                        sh -c "pip install --no-cache-dir flake8==7.1.1 && flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics && flake8 . --count --exit-zero --max-complexity=10 --max-line-length=120 --statistics | tee /app/lint-report.txt"
                '''
                archiveArtifacts artifacts: 'app/lint-report.txt', allowEmptyArchive: true
            }
        }

        stage('Stage 2: Code Build') {
            steps {
                echo '=== Stage 2: Installing dependencies and building the application image ==='
                sh '''
                    # Install dependencies and sanity-check the app compiles
                    docker run --rm -v "$HOST_WORKSPACE/app":/app -w /app python:3.12-slim \
                        sh -c "pip install --no-cache-dir -r requirements.txt && python -m py_compile app.py"

                    # Build the web application Docker image
                    docker build -t ${WEB_IMAGE} -f app/Dockerfile app/
                '''
            }
        }

        stage('Stage 3: Containerized Deployment') {
            steps {
                echo '=== Stage 3: Deploying DB and Web containers ==='
                sh '''
                    # Clean up any previous run
                    docker rm -f ${WEB_CONTAINER} ${DB_CONTAINER} ${SELENIUM_CONTAINER} ${TEST_CONTAINER} || true
                    docker network rm ${DOCKER_NETWORK} || true

                    # Create isolated network
                    docker network create ${DOCKER_NETWORK}

                    # Start MySQL database container
                    docker run -d --name ${DB_CONTAINER} \
                        --network ${DOCKER_NETWORK} \
                        -e MYSQL_ROOT_PASSWORD=rootpassword \
                        -e MYSQL_DATABASE=notesdb \
                        -e MYSQL_USER=appuser \
                        -e MYSQL_PASSWORD=apppassword \
                        mysql:8.0

                    # Wait for MySQL to be ready
                    echo "Waiting for MySQL to be ready..."
                    for i in $(seq 1 30); do
                        if docker exec ${DB_CONTAINER} mysqladmin ping -h localhost -uroot -prootpassword --silent; then
                            echo "MySQL is ready."
                            break
                        fi
                        echo "Waiting... ($i)"
                        sleep 2
                    done

                    # Start the web application container
                    docker run -d --name ${WEB_CONTAINER} \
                        --network ${DOCKER_NETWORK} \
                        -e DB_HOST=${DB_CONTAINER} \
                        -e DB_PORT=3306 \
                        -e DB_USER=appuser \
                        -e DB_PASSWORD=apppassword \
                        -e DB_NAME=notesdb \
                        -p ${APP_PORT}:5000 \
                        ${WEB_IMAGE}

                    # Wait for the web app to become healthy
                    echo "Waiting for web app to be ready..."
                    for i in $(seq 1 30); do
                        if docker run --rm --network ${DOCKER_NETWORK} curlimages/curl:8.10.1 -sSf http://${WEB_CONTAINER}:5000/health > /dev/null; then
                            echo "Web app is healthy."
                            break
                        fi
                        echo "Waiting for web... ($i)"
                        sleep 2
                    done

                    # Verify the app is reachable on the host-mapped port
                    curl -sSf http://localhost:${APP_PORT}/health
                '''
            }
        }

        stage('Stage 4: Containerized Selenium Testing') {
            steps {
                echo '=== Stage 4: Running Selenium tests in containers ==='
                sh '''
                    mkdir -p reports

                    # Start Selenium standalone Chrome
                    docker run -d --name ${SELENIUM_CONTAINER} \
                        --network ${DOCKER_NETWORK} \
                        --shm-size=2g \
                        selenium/standalone-chrome:4.27.0

                    # Wait for Selenium to be ready
                    echo "Waiting for Selenium to be ready..."
                    for i in $(seq 1 30); do
                        if docker run --rm --network ${DOCKER_NETWORK} curlimages/curl:8.10.1 -sSf http://${SELENIUM_CONTAINER}:4444/wd/hub/status | grep -q '"ready":true'; then
                            echo "Selenium is ready."
                            break
                        fi
                        echo "Waiting for Selenium... ($i)"
                        sleep 2
                    done

                    # Build the test image
                    docker build -t ${TEST_IMAGE} -f tests/Dockerfile tests/

                    # Run the tests; capture exit code but always collect report
                    set +e
                    docker run --rm --name ${TEST_CONTAINER} \
                        --network ${DOCKER_NETWORK} \
                        -e APP_URL=http://${WEB_CONTAINER}:5000 \
                        -e SELENIUM_REMOTE_URL=http://${SELENIUM_CONTAINER}:4444/wd/hub \
                        -v "$HOST_WORKSPACE/reports":/reports \
                        ${TEST_IMAGE}
                    TEST_EXIT=$?
                    set -e

                    echo "Test container exit code: ${TEST_EXIT}"
                    ls -la reports || true

                    # Fail the stage if tests failed
                    exit ${TEST_EXIT}
                '''
            }
            post {
                always {
                    junit allowEmptyResults: true, testResults: 'reports/report.xml'
                    archiveArtifacts artifacts: 'reports/report.xml', allowEmptyArchive: true
                }
            }
        }

        stage('Stage 5: Cleanup Containers') {
            steps {
                echo '=== Stage 5: Cleaning up running containers (images kept for traceability) ==='
                sh '''
                    docker rm -f ${WEB_CONTAINER} ${DB_CONTAINER} ${SELENIUM_CONTAINER} ${TEST_CONTAINER} || true
                    docker network rm ${DOCKER_NETWORK} || true
                '''
            }
        }
    }

    post {
        always {
            script {
                def status = currentBuild.currentResult
                def color = status == 'SUCCESS' ? 'GREEN' : 'RED'
                def reportPath = "${WORKSPACE}/reports/report.xml"
                def reportExists = fileExists('reports/report.xml')

                emailext(
                    subject: "${env.JOB_NAME} - Build #${env.BUILD_NUMBER} - ${status}",
                    body: """
                        <html>
                        <body>
                            <h2 style="color:${color};">Jenkins Pipeline ${status}</h2>
                            <p><strong>Job:</strong> ${env.JOB_NAME}</p>
                            <p><strong>Build Number:</strong> ${env.BUILD_NUMBER}</p>
                            <p><strong>Status:</strong> ${status}</p>
                            <p><strong>Build URL:</strong> <a href="${env.BUILD_URL}">${env.BUILD_URL}</a></p>
                            <p><strong>Console Output:</strong> <a href="${env.BUILD_URL}console">${env.BUILD_URL}console</a></p>
                            <p>The Selenium JUnit test report (report.xml) is attached when available.</p>
                        </body>
                        </html>
                    """,
                    mimeType: 'text/html',
                    to: 'sufiansiddique50@gmail.com',
                    attachmentsPattern: 'reports/report.xml',
                    attachLog: false
                )
            }
        }
        success {
            echo 'Pipeline completed successfully.'
        }
        failure {
            echo 'Pipeline failed. Check console output and attached report.'
        }
    }
}
