package main

test_valid_hardened_deployment_passes {
  count(deny) == 0 with input as {
    "kind": "Deployment",
    "spec": {
      "template": {
        "spec": {
          "securityContext": {"runAsNonRoot": true},
          "containers": [{
            "name": "api",
            "image": "ghcr.io/example/api@sha256:abcdef",
            "resources": {
              "requests": {"cpu": "100m", "memory": "128Mi"},
              "limits": {"cpu": "500m", "memory": "256Mi"}
            },
            "securityContext": {
              "allowPrivilegeEscalation": false,
              "readOnlyRootFilesystem": true
            }
          }]
        }
      }
    }
  }
}

test_latest_tag_and_root_are_denied {
  violations := deny with input as {
    "kind": "Deployment",
    "spec": {
      "template": {
        "spec": {
          "securityContext": {"runAsNonRoot": false},
          "containers": [{
            "name": "api",
            "image": "modern-devops-api:latest",
            "securityContext": {
              "allowPrivilegeEscalation": true,
              "readOnlyRootFilesystem": false
            }
          }]
        }
      }
    }
  }
  count(violations) == 6
}
