# Kubernetes Daily Health Monitor
# Read-only: this script collects status and writes a timestamped report.
[CmdletBinding()]
param(
    [string]$Namespace = "modern-devops",
    [string]$ArgoNamespace = "argocd",
    [string]$ReportDirectory = ".\reports\k8s-monitoring"
)

$ErrorActionPreference = "Continue"
$timestamp = Get-Date -Format "yyyyMMdd-HHmmss"
$runTime = Get-Date -Format "yyyy-MM-dd HH:mm:ss zzz"
$reportPath = Join-Path (Get-Location) $ReportDirectory
New-Item -ItemType Directory -Path $reportPath -Force | Out-Null
$reportFile = Join-Path $reportPath "k8s-health-$timestamp.txt"

$script:Report = [System.Collections.Generic.List[string]]::new()
$script:Issues = [System.Collections.Generic.List[string]]::new()

function Add-Section {
    param([string]$Title)
    $script:Report.Add("")
    $script:Report.Add(("=" * 78))
    $script:Report.Add($Title)
    $script:Report.Add(("=" * 78))
}

function Add-CommandOutput {
    param(
        [string]$Title,
        [string[]]$Arguments,
        [switch]$CheckOutput
    )
    Add-Section $Title
    $script:Report.Add(("kubectl " + ($Arguments -join " ")))
    try {
        $output = & kubectl @Arguments 2>&1
        $exitCode = $LASTEXITCODE
        foreach ($line in $output) { $script:Report.Add([string]$line) }

        if ($exitCode -ne 0) {
            $script:Report.Add("[COMMAND FAILED: exit code $exitCode]")
            $script:Issues.Add("$Title command failed (exit code $exitCode)")
        }
        elseif ($CheckOutput -and $output) {
            foreach ($line in $output) {
                $text = [string]$line
                if ($text -match '\b(NotReady|CrashLoopBackOff|ImagePullBackOff|ErrImagePull|Pending|CreateContainerConfigError|CreateContainerError|Failed|Unknown)\b') {
                    $script:Issues.Add("$Title contains a potential issue: $text")
                }
            }
        }
    }
    catch {
        $script:Report.Add("[ERROR] $($_.Exception.Message)")
        $script:Issues.Add("$Title could not be collected")
    }
}

$script:Report.Add("KUBERNETES DAILY HEALTH REPORT")
$script:Report.Add("Generated: $runTime")
$script:Report.Add("Computer: $env:COMPUTERNAME")
$script:Report.Add("Project: Modern DevOps Platform")
$script:Report.Add("Mode: READ-ONLY - no cluster changes are performed")

Add-Section "1. TOOL AVAILABILITY"
$kubectlCommand = Get-Command kubectl -ErrorAction SilentlyContinue
if (-not $kubectlCommand) {
    $script:Report.Add("[CRITICAL] kubectl was not found in PATH.")
    $script:Issues.Add("kubectl is not installed or not available in PATH")
}
else {
    $script:Report.Add("kubectl: $($kubectlCommand.Source)")
    $version = & kubectl version --client 2>&1
    $script:Report.Add(($version | Out-String).Trim())
}

if ($kubectlCommand) {
    Add-CommandOutput "2. CURRENT CONTEXT" @("config", "current-context")
    Add-CommandOutput "3. CLUSTER CONNECTIVITY" @("cluster-info")
    Add-CommandOutput "4. NODE STATUS" @("get", "nodes", "-o", "wide") -CheckOutput
    Add-CommandOutput "5. NODE RESOURCE USAGE (Metrics Server required)" @("top", "nodes")
    Add-CommandOutput "6. NAMESPACES" @("get", "namespaces")
    Add-CommandOutput "7. PODS - ALL NAMESPACES" @("get", "pods", "-A", "-o", "wide") -CheckOutput
    Add-CommandOutput "8. DEPLOYMENTS - ALL NAMESPACES" @("get", "deployments", "-A")
    Add-CommandOutput "9. DEPLOYMENTS - TARGET NAMESPACE" @("get", "deployments", "-n", $Namespace, "-o", "wide")
    Add-CommandOutput "10. SERVICES - TARGET NAMESPACE" @("get", "services", "-n", $Namespace)
    Add-CommandOutput "11. ENDPOINTSLICES - TARGET NAMESPACE" @("get", "endpointslices", "-n", $Namespace)
    Add-CommandOutput "12. INGRESS - TARGET NAMESPACE" @("get", "ingress", "-n", $Namespace)
    Add-CommandOutput "13. HPA - TARGET NAMESPACE" @("get", "hpa", "-n", $Namespace)
    Add-CommandOutput "14. POD DISRUPTION BUDGETS - TARGET NAMESPACE" @("get", "pdb", "-n", $Namespace)
    Add-CommandOutput "15. NETWORK POLICIES - TARGET NAMESPACE" @("get", "networkpolicy", "-n", $Namespace)
    Add-CommandOutput "16. ARGO CD APPLICATIONS" @("get", "applications", "-n", $ArgoNamespace)
    Add-CommandOutput "17. RECENT WARNING EVENTS - ALL NAMESPACES" @(
        "get", "events", "-A",
        "--field-selector", "type=Warning",
        "--sort-by=.lastTimestamp"
    ) -CheckOutput
}

Add-Section "18. MONITORING SUMMARY"
if ($script:Issues.Count -eq 0) {
    $script:Report.Add("No command failures or known unhealthy pod/node indicators were detected by this basic report.")
    $script:Report.Add("This is not a guarantee that every application or dependency is healthy.")
}
else {
    $script:Report.Add("Potential issues detected: $($script:Issues.Count)")
    $index = 1
    foreach ($issue in $script:Issues) {
        $script:Report.Add("$index. $issue")
        $index++
    }
}
$script:Report.Add("")
$script:Report.Add("IMPORTANT:")
$script:Report.Add("- 'kubectl top' may fail when Metrics Server is not installed or ready.")
$script:Report.Add("- An absent optional resource (for example, Ingress) may produce a harmless command error.")
$script:Report.Add("- Review Argo CD application details and application-level health separately.")
$script:Report.Add("- This script does not inspect application logs, external dependencies, or business transactions.")

$script:Report | Set-Content -Path $reportFile -Encoding UTF8
Write-Host ""
Write-Host "Kubernetes daily monitoring completed." -ForegroundColor Green
Write-Host "Report: $reportFile" -ForegroundColor Cyan
Write-Host "Potential issues detected: $($script:Issues.Count)" -ForegroundColor Yellow
Write-Host "Read-only mode: no Kubernetes resources were changed." -ForegroundColor Green
