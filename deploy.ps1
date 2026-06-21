<#
.SYNOPSIS
  Build, tag, and (re)deploy the int-tks-demo DB-backed microservice.

.DESCRIPTION
  One-step workflow for the locked-down OpenShift cluster (no local Docker,
  no integrated registry). It:
    1. Builds the image in-cluster from ./db-app (oc binary Docker build).
    2. Pushes it to the Nexus hosted repo (port 6009).
    3. Tags the pushed image as :<version>, :latest, and :<git-sha> via
       `oc image mirror` (no local Docker needed).
    4. Restarts the deployment so the new :latest image is pulled.

  Prerequisites:
    - Logged in:  oc login ... (project int-tks-demo)
    - Push secret 'nexus-6009' present in the project (created once already).

.PARAMETER Version
  Semantic version tag to publish (default: 1.0.<build-number-ish timestamp>).

.PARAMETER SkipBuild
  Skip the in-cluster build and only (re)tag + redeploy the existing :1.0 image.

.EXAMPLE
  ./deploy.ps1 -Version 1.1.0
#>
[CmdletBinding()]
param(
    [string]$Version = "",
    [switch]$SkipBuild
)

$ErrorActionPreference = "Stop"

# --- config ---------------------------------------------------------------
$Namespace   = "int-tks-demo"
$BuildName   = "abhi-globe-demo"
$PushSecret  = "nexus-6009"
$Registry    = "incetks2000.corp.amdocs.com:6009"
$Repo        = "$Registry/$Namespace/$BuildName"
$BuildTag    = "1.0"                      # tag the BuildConfig output writes to
$ContextDir  = Join-Path $PSScriptRoot "db-app"
$Deployment  = "int-tks-demo-web"
$Container   = "web"

function Step($msg) { Write-Host "`n=== $msg ===" -ForegroundColor Cyan }

# --- preconditions --------------------------------------------------------
Step "Checking login"
$who = (oc whoami) 2>&1
if ($LASTEXITCODE -ne 0) { throw "Not logged in. Run: oc login ... (project $Namespace)" }
Write-Host "Logged in as: $who"
oc project $Namespace | Out-Null

$GitSha = (git -C $PSScriptRoot rev-parse --short HEAD).Trim()
if (-not $Version) {
    $Version = "1.0." + (Get-Date -Format "yyMMddHHmm")
}
Write-Host "Version : $Version"
Write-Host "Git SHA : $GitSha"

# --- 1) build -------------------------------------------------------------
if (-not $SkipBuild) {
    Step "Building image in-cluster (output -> $Repo`:$BuildTag)"
    # (Re)create the BuildConfig so output + push secret are guaranteed correct.
    oc delete buildconfig/$BuildName -n $Namespace --ignore-not-found | Out-Null
    oc new-build --name=$BuildName --binary --strategy=docker --to-docker=true `
        --to="$Repo`:$BuildTag" --push-secret=$PushSecret -n $Namespace | Out-Null
    oc start-build $BuildName --from-dir="$ContextDir" --follow -n $Namespace
    if ($LASTEXITCODE -ne 0) { throw "Build/push failed." }
} else {
    Step "SkipBuild set - using existing $Repo`:$BuildTag"
}

# --- 2) tag (latest + version + git sha) ----------------------------------
Step "Tagging image: $Version, latest, $GitSha"
$authJson = oc get secret $PushSecret -n $Namespace -o jsonpath='{.data.\.dockerconfigjson}'
if (-not $authJson) { throw "Push secret '$PushSecret' not found in $Namespace." }
$cfgPath = Join-Path $env:TEMP "nexus-auth-$PID.json"
[System.Text.Encoding]::UTF8.GetString([System.Convert]::FromBase64String($authJson)) |
    Set-Content -Path $cfgPath -Encoding ascii
try {
    oc image mirror --insecure --keep-manifest-list --registry-config="$cfgPath" `
        "$Repo`:$BuildTag" "$Repo`:$Version" "$Repo`:latest" "$Repo`:$GitSha"
    if ($LASTEXITCODE -ne 0) { throw "Tagging (oc image mirror) failed." }
}
finally {
    Remove-Item $cfgPath -ErrorAction SilentlyContinue
}

# --- 3) deploy ------------------------------------------------------------
Step "Restarting deployment to pull :latest"
oc rollout restart deployment/$Deployment -n $Namespace
oc rollout status deployment/$Deployment --timeout=180s -n $Namespace
if ($LASTEXITCODE -ne 0) { throw "Rollout failed." }

# --- 4) verify ------------------------------------------------------------
Step "Verifying endpoint"
$host_ = oc get route $Deployment -n $Namespace -o jsonpath='{.spec.host}'
try {
    $health = (Invoke-WebRequest -Uri "https://$host_/healthz" -UseBasicParsing -TimeoutSec 15).Content
    Write-Host "healthz: $health"
} catch {
    Write-Warning "Health check failed: $($_.Exception.Message)"
}

Write-Host "`nDone." -ForegroundColor Green
Write-Host "Tags published: $Version, latest, $GitSha"
Write-Host "URL: https://$host_/"
