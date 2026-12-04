# Jenkins pipeline guide

## Design

The controller schedules work and stores pipeline state. A dedicated Linux agent that has Docker access executes the pipeline; the controller container deliberately does not mount the Docker socket. This keeps image builds off the controller and prevents controller-level Docker access.

`Jenkinsfile` is declarative pipeline-as-code. It checks out the repository, then runs two independent quality gates in parallel:

1. unit tests produce a JUnit report; and
2. `pip-audit` checks declared Python dependencies.

Only after both gates pass does Jenkins build and inspect the Docker image. Publishing is opt-in through the `PUBLISH_IMAGE` parameter so a normal validation build never contacts a registry.

## One-time Jenkins configuration

1. Start the controller with `docker compose -f docker-compose.jenkins.yml up --build`.
2. Install the suggested setup plugins and create an administrator account.
3. Register a Linux build agent with Docker installed and labels `linux` and `docker`.
4. In **Manage Jenkins → System → Global Pipeline Libraries**, add `jenkins/shared-library` as `modern-devops-shared-library`. Use the same repository and a branch containing this directory.
5. Create a Pipeline job from SCM and point it at `Jenkinsfile`.
6. To publish an image, create a username/password credential named `container-registry`, set the `CONTAINER_REGISTRY` environment variable on the job, and run with `PUBLISH_IMAGE=true`.

## Security boundaries

- Credentials are looked up by Jenkins credential ID and are not committed.
- Registry publishing is disabled by default.
- The controller does not receive the Docker socket.
- Production use should use short-lived identity (for example, OIDC) and a dedicated build-agent pool instead of static registry credentials.

## Relation to GitHub Actions

GitHub Actions remains the pull-request gate and produces the same test artifact. Jenkins demonstrates a second CI platform, shared-library governance, controller/agent separation, and a controlled registry-publishing pattern. In a real organization, use one platform as the required merge gate unless there is an explicit migration or release-engineering reason to run both.
