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
    booleanParam(
      name: 'RUN_TRIVY_SCAN',
      defaultValue: true,
      description: 'Scan the built image for HIGH/CRITICAL CVEs using Trivy.'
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

    stage('Quality and DevSecOps gates') {
      parallel {
        stage('Lint, Unit tests & Coverage') {
          agent {
            docker {
              image 'python:3.12-slim'
              args '-u root:root'
              reuseNode true
            }
          }
          steps {
            pythonCi.installDependencies('requirements.txt')
            pythonCi.lintSource()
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

        stage('OPA policy check') {
          agent {
            docker {
              image 'openpolicyagent/conftest:v0.56.0'
              args '-u root:root'
              reuseNode true
            }
          }
          steps {
            sh '''
              conftest verify -p policies/kubernetes
              conftest test -p policies/kubernetes kubernetes/base/deployment.yaml kubernetes/rollouts/modern-devops-rollout.yaml
            '''
          }
        }
      }
    }

    stage('Build image') {
      agent { label 'linux && docker' }
      steps {
        script {
          appImage = docker.build(
            "${env.IMAGE_NAME}:${env.IMAGE_TAG}",
            "--build-arg GIT_SHA=${env.IMAGE_TAG} ."
          )
        }
      }
    }

    stage('Scan image (Trivy)') {
      when { expression { return params.RUN_TRIVY_SCAN } }
      agent { label 'linux && docker' }
      steps {
        sh '''
          docker run --rm \
            -v /var/run/docker.sock:/var/run/docker.sock \
            aquasec/trivy:0.58.1 image \
            --exit-code 1 \
            --ignore-unfixed \
            --severity HIGH,CRITICAL \
            "$IMAGE_NAME:$IMAGE_TAG"
        '''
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
      archiveArtifacts artifacts: 'test-results/*', allowEmptyArchive: true
      cleanWs deleteDirs: true, notFailBuild: true
    }
  }
}
