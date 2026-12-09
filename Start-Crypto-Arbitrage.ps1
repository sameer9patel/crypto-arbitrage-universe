$ErrorActionPreference = "Stop"

$workspace = (Resolve-Path (Split-Path -Parent $MyInvocation.MyCommand.Path)).Path
$backendUrl = "http://127.0.0.1:8010/health"
$dashboardUrl = "http://127.0.0.1:5175/"
$backendPython = Join-Path $workspace "backend\.venv\Scripts\python.exe"
$frontendDirectory = Join-Path $workspace "frontend"
$backendRunner = $null

function Test-Url {
    param([string]$Url)

    try {
        Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 2 | Out-Null
        return $true
    } catch {
        return $false
    }
}

$missingFiles = @()
if (Test-Path $backendPython) {
    try {
        & $backendPython -c "import uvicorn" 2>$null
        if ($LASTEXITCODE -eq 0) {
            $backendRunner = $backendPython
        }
    } catch {}
}
if (-not $backendRunner) {
    $systemPython = Get-Command python.exe -ErrorAction SilentlyContinue
    if ($systemPython) {
        try {
            & $systemPython.Source -c "import uvicorn" 2>$null
            if ($LASTEXITCODE -eq 0) {
                $backendRunner = $systemPython.Source
            }
        } catch {}
    }
}
if (-not $backendRunner) {
    $missingFiles += "Backend Python runtime with uvicorn"
}
if (-not (Test-Path (Join-Path $frontendDirectory "node_modules"))) {
    $missingFiles += "Frontend dependencies: $frontendDirectory\node_modules"
}
if ($missingFiles.Count -gt 0) {
    Add-Type -AssemblyName PresentationFramework
    [System.Windows.MessageBox]::Show(
        "Cannot start the application because required files are missing:`n`n$($missingFiles -join "`n`n")",
        "Crypto Arbitrage Universe",
        "OK",
        "Error"
    ) | Out-Null
    exit 1
}

$backendRunning = Test-Url $backendUrl
$dashboardRunning = Test-Url $dashboardUrl

if (-not $backendRunning) {
    $backendCommand = "Set-Location -LiteralPath '$workspace\backend'; & '$backendRunner' -m uvicorn app.api.main:app --host 127.0.0.1 --port 8010"
    Start-Process -FilePath "powershell.exe" -ArgumentList @("-NoExit", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", $backendCommand)
}

if (-not $dashboardRunning) {
    $frontendCommand = "Set-Location '$workspace\frontend'; npm run dev -- --host 127.0.0.1"
    Start-Process -FilePath "powershell.exe" -ArgumentList @("-NoExit", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", $frontendCommand)
}

for ($i = 0; $i -lt 60; $i++) {
    if ((Test-Url $dashboardUrl) -and (Test-Url $backendUrl)) {
        break
    }
    Start-Sleep -Milliseconds 500
}

if ((Test-Url $dashboardUrl) -and (Test-Url $backendUrl)) {
    Start-Process $dashboardUrl
} else {
    $startedFrontend = Test-Url $dashboardUrl
    $startedBackend = Test-Url $backendUrl
    Add-Type -AssemblyName PresentationFramework
    [System.Windows.MessageBox]::Show(
        "Startup timed out.`n`nBackend: $(if ($startedBackend) {'running'} else {'not reachable'})`nDashboard: $(if ($startedFrontend) {'running'} else {'not reachable'})",
        "Crypto Arbitrage Universe",
        "OK",
        "Warning"
    ) | Out-Null
}
