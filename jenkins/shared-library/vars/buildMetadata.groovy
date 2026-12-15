def call() {
  return sh(returnStdout: true, script: 'git rev-parse --short=12 HEAD').trim()
}
