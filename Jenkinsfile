pipeline {
    agent any

    options {
        skipDefaultCheckout(true)
        timestamps()
        ansiColor('xterm')
        disableConcurrentBuilds()
        skipStagesAfterUnstable()
    }

    environment {
        PYTHONUNBUFFERED = '1'
        CI = 'true'
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Tests et builds') {
            parallel {
                stage('Plateforme Spring Boot') {
                    steps {
                        dir('jee/medvision-platform') {
                            sh 'mvn -B -ntp verify'
                        }
                    }
                    post {
                        always {
                            junit allowEmptyResults: true,
                                  testResults: 'jee/medvision-platform/*/target/surefire-reports/*.xml'
                        }
                    }
                }

                stage('Recherche Python') {
                    steps {
                        dir('deep-learning/medvision_research') {
                            sh 'python3 -m venv .jenkins-venv'
                            sh '. .jenkins-venv/bin/activate && python -m pip install --upgrade pip'
                            sh '. .jenkins-venv/bin/activate && pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu'
                            sh '. .jenkins-venv/bin/activate && pip install -r requirements.txt "pytest>=8,<9"'
                            sh '. .jenkins-venv/bin/activate && python -m pytest -q tests'
                            sh '. .jenkins-venv/bin/activate && python -c "import json; json.load(open(\"notebooks/MedVision_GPU_Campaign.ipynb\", encoding=\"utf-8\"))"'
                            sh '. .jenkins-venv/bin/activate && python run.py --list'
                        }
                    }
                }

                stage('Service ai-inference') {
                    steps {
                        dir('jee/ai-inference') {
                            sh 'python3 -m venv .jenkins-venv'
                            sh '. .jenkins-venv/bin/activate && python -m pip install --upgrade pip'
                            sh '. .jenkins-venv/bin/activate && pip install torch --index-url https://download.pytorch.org/whl/cpu'
                            sh '. .jenkins-venv/bin/activate && pip install -r requirements.txt "pytest>=8,<9"'
                            sh '. .jenkins-venv/bin/activate && python -m pytest -q tests'
                        }
                    }
                }

                stage('Front React') {
                    steps {
                        dir('jee/medvision-web') {
                            sh 'npm ci'
                            sh 'npm run build'
                        }
                    }
                }
            }
        }

        stage('Images Docker') {
            steps {
                dir('jee/medvision-platform') {
                    sh 'mvn -B -ntp -q package -DskipTests'
                    sh 'mkdir -p ../ai-inference/wheels'
                    sh 'docker compose config --quiet'
                    sh 'docker compose build'
                }
            }
        }
    }

    post {
        always {
            archiveArtifacts artifacts: '**/target/surefire-reports/*.xml, **/target/site/jacoco/**, **/dist/**',
                             allowEmptyArchive: true,
                             fingerprint: true
            cleanWs(deleteDirs: true, notFailBuild: true)
        }
    }
}
