# DevSecOps controls

The GitHub Actions reusable workflow has a required dependency-audit job. It installs `pip-audit`, checks the declared requirements for known vulnerabilities, and blocks the Docker build if the audit fails. The Jenkins pipeline applies the same gate in parallel with unit tests.

This is intentionally a dependency check, not a claim of complete application security. A production implementation should also add secret scanning, container-image scanning, SBOM generation, signed images, infrastructure-as-code scanning, and policy enforcement. Those controls require a registry, signing identity, and deployment environment; none are created or stored locally by this project.

When an audit fails, first identify whether a fixed version can be adopted without breaking the service. Update the constrained dependency, rerun tests, and then rerun the audit. Do not suppress a finding without a recorded risk decision and expiry date.
