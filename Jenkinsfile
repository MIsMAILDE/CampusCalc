// CampusCalc. The Windows agent supplies Git, Python and Docker Desktop.
pipeline {
    agent { label 'campus-windows' }
    options {
        skipDefaultCheckout(true)
        disableConcurrentBuilds()
        timeout(time: 35, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '20'))
    }
    triggers { pollSCM('H/3 * * * *') }
    parameters {
        booleanParam(name: 'PUBLISH', defaultValue: false, description: 'Publish this build to Docker Hub')
        booleanParam(name: 'DEPLOY', defaultValue: false, description: 'Publish and deploy to the configured Azure App Service')
    }
    stages {
        stage('Checkout') {
            steps {
                checkout scm
                script {
                    def revision = bat(returnStdout: true, script: '@git rev-parse --short=10 HEAD').trim()
                    env.APP_VERSION = "jenkins-${env.BUILD_NUMBER}-${revision}"
                }
                echo "Release ${env.APP_VERSION}"
            }
        }
        stage('Install dependencies') {
            steps {
                bat '''
                    @echo off
                    where py >nul 2>&1
                    if errorlevel 1 (
                        python -m venv .venv
                    ) else (
                        py -3 -m venv .venv
                    )
                    if errorlevel 1 exit /b 1
                    .venv\\Scripts\\python.exe -m pip install --disable-pip-version-check -r requirements.txt
                '''
            }
        }
        stage('Build') {
            steps { bat '.venv\\Scripts\\python.exe -m compileall -q app.py test_app.py ci' }
        }
        stage('Test') {
            steps { bat '.venv\\Scripts\\python.exe -m unittest -v' }
        }
        stage('Docker build') {
            steps {
                bat 'docker build --build-arg APP_VERSION=%APP_VERSION% -t mismailde/campuscalc:%APP_VERSION% .'
            }
        }
        stage('Test container') {
            steps { bat '.venv\\Scripts\\python.exe ci\\release.py smoke' }
        }
        stage('Publish image') {
            when { expression { params.PUBLISH || params.DEPLOY } }
            steps {
                withCredentials([usernamePassword(credentialsId: 'campus-dockerhub', usernameVariable: 'HUB_USER', passwordVariable: 'HUB_TOKEN')]) {
                    bat '@.venv\\Scripts\\python.exe ci\\release.py publish'
                }
            }
        }
        stage('Deploy to Azure') {
            when { expression { params.DEPLOY } }
            steps {
                withCredentials([file(credentialsId: 'campus-azure', variable: 'AZURE_FILE')]) {
                    bat '@.venv\\Scripts\\python.exe ci\\release.py azure-jenkins'
                }
            }
        }
        stage('Verify Azure') {
            when { expression { params.DEPLOY } }
            steps { bat '.venv\\Scripts\\python.exe ci\\release.py verify' }
        }
    }
}
