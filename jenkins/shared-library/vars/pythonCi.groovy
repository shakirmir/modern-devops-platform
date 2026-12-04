def installDependencies(String requirementsFile) {
  sh """
    python -m pip install --upgrade pip
    python -m pip install -r '${requirementsFile}'
  """
}

def runTests(String reportPath) {
  sh """
    mkdir -p \"$(dirname '${reportPath}')\"
    python -m pytest -v --junitxml='${reportPath}'
  """
}

def auditDependencies(String requirementsFile) {
  sh """
    python -m pip install pip-audit
    pip-audit -r '${requirementsFile}'
  """
}
