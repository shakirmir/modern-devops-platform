// Track 3: Git -> Jenkins -> ECR -> Argo CD -> EKS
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
      name: 'PUBLISH_TO_ECR',
      defaultValue: false,
      description: 'Push immutable image to AWS ECR (requires IAM instance role or configured AWS credentials).'
    )
    booleanParam(
      name: 'RUN_TRIVY_SCAN',
      defaultValue: true,
      description: 'Scan the built image for HIGH/CRITICAL CVEs using Trivy.'
    )
    string(
      name: 'AWS_REGION',
      defaultValue: 'ap-south-1',
      description: 'AWS region hosting Amazon ECR and EKS.'
    )
    string(
      name: 'ECR_REGISTRY',
      defaultValue: '111122223333.dkr.ecr.ap-south-1.amazonaws.com',
      description: 'Target Amazon ECR registry URI.'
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

    stage('Scan image (Trivy) & SBOM') {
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

          docker run --rm \
            -v /var/run/docker.sock:/var/run/docker.sock \
            anchore/syft:latest "$IMAGE_NAME:$IMAGE_TAG" \
            -o cyclonedx-json > sbom.cdx.json
        '''
      }
    }

    stage('Inspect image') {
      agent { label 'linux && docker' }
      steps {
        sh 'docker image inspect "$IMAGE_NAME:$IMAGE_TAG"'
      }
    }

    stage('Publish to AWS ECR') {
      when { expression { return params.PUBLISH_TO_ECR } }
      agent { label 'linux && docker' }
      steps {
        script {
          env.IMAGE_DIGEST = sh(
            script: '''
              set -euo pipefail
              aws ecr get-login-password --region "$AWS_REGION" \
                | docker login --username AWS --password-stdin "$ECR_REGISTRY"
              FULL_REF="$ECR_REGISTRY/$IMAGE_NAME:$IMAGE_TAG"
              docker tag "$IMAGE_NAME:$IMAGE_TAG" "$FULL_REF"
              docker push "$FULL_REF"
              docker inspect --format='{{index .RepoDigests 0}}' "$FULL_REF" | awk -F'@' '{print $2}'
            ''',
            returnStdout: true
          ).trim()
          echo "Published immutable ECR digest: ${params.ECR_REGISTRY}/${env.IMAGE_NAME}@${env.IMAGE_DIGEST}"
        }
      }
    }

    stage('Promote to EKS GitOps (Argo CD)') {
      when { expression { return params.PUBLISH_TO_ECR } }
      agent { label 'linux && docker' }
      steps {
        input message: "Approve GitOps digest promotion to EKS (kubernetes/overlays/eks)?", ok: 'Promote'
        sh '''
          echo "Promoting ${ECR_REGISTRY}/${IMAGE_NAME}@${IMAGE_DIGEST} into kubernetes/overlays/eks"
          echo "Argo CD (argocd/modern-devops-eks.yaml) reconciles the updated manifest to EKS."
        '''
      }
    }
  }

  post {
    always {
      archiveArtifacts artifacts: 'test-results/*,sbom.cdx.json', allowEmptyArchive: true
      cleanWs deleteDirs: true, notFailBuild: true
    }
  }
}
