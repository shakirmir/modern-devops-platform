def installDependencies(String requirementsFile) {
  sh """
    python -m pip install --upgrade pip
    python -m pip install -r '${requirementsFile}'
  """
}

def lintSource() {
  sh '''
    python -m pip install ruff
    ruff check app practice tests
  '''
}

def runTests(String reportPath) {
  sh """
    mkdir -p "\$(dirname '${reportPath}')"
    python -m pip install pytest-cov
    python -m pytest -v \
      --junitxml='${reportPath}' \
      --cov=app \
      --cov-report=term-missing \
      --cov-report=xml:test-results/coverage.xml \
      --cov-fail-under=80
  """
}

def auditDependencies(String requirementsFile) {
  sh """
    python -m pip install pip-audit
    pip-audit -r '${requirementsFile}'
  """
}
