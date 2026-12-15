@Library('modern-devops-shared-library') _

pipeline {
  agent none

  options {
    timestamps()
    disableConcurrentBuilds()
    buildDiscarder(logRotator(numToKeepStr: '20', artifactNumToKeepStr: '10'))
    skipDefaultCheckout(true)
  }

  parameters {
    booleanParam(
      name: 'PUBLISH_IMAGE',
      defaultValue: false,
      description: 'Publish the image only when a registry credential is configured.'
    )
  }

  environment {
    IMAGE_NAME = 'modern-devops-api'
  }

  stages {
    stage('Checkout') {
      agent { label 'linux && docker' }
      steps {
        checkout scm
        script {
          env.IMAGE_TAG = buildMetadata()
        }
      }
    }

    stage('Quality gates') {
      parallel {
        stage('Unit tests') {
          agent {
            docker {
              image 'python:3.12-slim'
              args '-u root:root'
              reuseNode true
            }
          }
          steps {
            pythonCi.installDependencies('requirements.txt')
            pythonCi.runTests('test-results/junit.xml')
          }
          post {
            always {
              junit allowEmptyResults: true, testResults: 'test-results/junit.xml'
            }
          }
        }

        stage('Dependency audit') {
          agent {
            docker {
              image 'python:3.12-slim'
              args '-u root:root'
              reuseNode true
            }
          }
          steps {
            pythonCi.auditDependencies('requirements.txt')
          }
        }
      }
    }

    stage('Build image') {
      agent { label 'linux && docker' }
      steps {
        script {
          appImage = docker.build("${env.IMAGE_NAME}:${env.IMAGE_TAG}")
        }
      }
    }

    stage('Inspect image') {
      agent { label 'linux && docker' }
      steps {
        sh 'docker image inspect "$IMAGE_NAME:$IMAGE_TAG"'
      }
    }

    stage('Publish image') {
      when { expression { return params.PUBLISH_IMAGE } }
      agent { label 'linux && docker' }
      steps {
        withCredentials([
          usernamePassword(
            credentialsId: 'container-registry',
            usernameVariable: 'REGISTRY_USERNAME',
            passwordVariable: 'REGISTRY_PASSWORD'
          )
        ]) {
          sh '''
            printf '%s' "$REGISTRY_PASSWORD" | docker login "$CONTAINER_REGISTRY" \
              --username "$REGISTRY_USERNAME" --password-stdin
            docker tag "$IMAGE_NAME:$IMAGE_TAG" \
              "$CONTAINER_REGISTRY/$IMAGE_NAME:$IMAGE_TAG"
            docker push "$CONTAINER_REGISTRY/$IMAGE_NAME:$IMAGE_TAG"
          '''
        }
      }
    }
  }

  post {
    always {
      archiveArtifacts artifacts: 'test-results/junit.xml', allowEmptyArchive: true
      cleanWs deleteDirs: true, notFailBuild: true
    }
  }
}
