# DevSecOps Controls

The reusable CI pipeline ([reusable-ci.yml](file:///d:/modern-devops-platform/.github/workflows/reusable-ci.yml)) enforces layered security controls before an image is built or promoted:

1. **Code Quality & Coverage**: `ruff check` and `pytest` with an 80% minimum coverage gate.
2. **Software Composition Analysis (SCA)**: `pip-audit` checks declared Python dependencies in `requirements.txt` for known CVEs (also enforced in `Jenkinsfile`).
3. **Secret Scanning**: `gitleaks` scans repository history to block leaked credentials or tokens.
4. **IaC & Policy-as-Code Gates**:
   - `checkov` scans Terraform modules and environment roots.
   - `conftest` validates rendered Kustomize overlays (`dev` and `production`) and Argo Rollouts manifests against OPA Rego rules in [required-resources.rego](file:///d:/modern-devops-platform/policies/kubernetes/required-resources.rego) (including `runAsNonRoot`, `readOnlyRootFilesystem`, `allowPrivilegeEscalation=false`, resource requests/limits, and blocking `:latest`).
5. **Container Image Hardening & Supply Chain**:
   - Multi-stage non-root image (`UID 10001`).
   - `trivy image` fails on `HIGH`/`CRITICAL` fixable CVEs.
   - `anchore/sbom-action` publishes a CycloneDX SBOM artifact (`sbom.cdx.json`).
   - When `push-image: true` (on `main`), the image is pushed to GHCR and signed by digest using `cosign` keyless OIDC (`id-token: write`).

## Exception Governance

Never suppress a finding silently. Any temporary risk acceptance must record: finding ID, owner, business justification, compensating control, and expiry date.
