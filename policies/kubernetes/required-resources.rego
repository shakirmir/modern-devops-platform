package main

is_workload_kind(kind) {
  kind == "Deployment"
}

is_workload_kind(kind) {
  kind == "Rollout"
}

deny[msg] {
  is_workload_kind(input.kind)
  container := input.spec.template.spec.containers[_]
  not container.resources.requests
  msg := sprintf("%s container %q must define resource requests", [input.kind, container.name])
}

deny[msg] {
  is_workload_kind(input.kind)
  container := input.spec.template.spec.containers[_]
  not container.resources.limits
  msg := sprintf("%s container %q must define resource limits", [input.kind, container.name])
}

deny[msg] {
  is_workload_kind(input.kind)
  container := input.spec.template.spec.containers[_]
  endswith(container.image, ":latest")
  msg := sprintf("%s container %q must not use mutable :latest image tag", [input.kind, container.name])
}

deny[msg] {
  is_workload_kind(input.kind)
  not input.spec.template.spec.securityContext.runAsNonRoot == true
  msg := sprintf("%s pod spec must set securityContext.runAsNonRoot=true", [input.kind])
}

deny[msg] {
  is_workload_kind(input.kind)
  container := input.spec.template.spec.containers[_]
  not container.securityContext.allowPrivilegeEscalation == false
  msg := sprintf("%s container %q must set allowPrivilegeEscalation=false", [input.kind, container.name])
}

deny[msg] {
  is_workload_kind(input.kind)
  container := input.spec.template.spec.containers[_]
  not container.securityContext.readOnlyRootFilesystem == true
  msg := sprintf("%s container %q must set readOnlyRootFilesystem=true", [input.kind, container.name])
}
