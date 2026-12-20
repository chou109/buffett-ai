param([switch]$NoBrowser)
$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot
$env:PYTHONUTF8 = '1'
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$url = 'http://127.0.0.1:3107'
function Test-BuffettResearchSite {
    try {
        $response = Invoke-RestMethod -Uri "$url/api/health" -TimeoutSec 2
        return ($response.service -eq 'buffett-ai' -and $response.ready)
    } catch { return $false }
}
if (-not (Test-Path -LiteralPath $python) -or -not (Test-Path -LiteralPath 'frontend\out\index.html')) {
    throw 'Missing environment or web build. See README.md.'
}
if (-not (Test-BuffettResearchSite)) {
    New-Item -ItemType Directory -Path 'logs' -Force | Out-Null
    if ((Get-Command ollama.exe -ErrorAction SilentlyContinue) -and -not (Get-Process -Name 'ollama' -ErrorAction SilentlyContinue)) {
        Start-Process -FilePath 'ollama.exe' -ArgumentList 'serve' -WindowStyle Hidden
    }
    $proc = Start-Process -FilePath $python -ArgumentList '-m','backend.app' -WorkingDirectory $PSScriptRoot -WindowStyle Hidden -RedirectStandardOutput 'logs\app.log' -RedirectStandardError 'logs\server.log' -PassThru
    for ($attempt=1; $attempt -le 25; $attempt++) {
        if (Test-BuffettResearchSite) { break }
        if ($proc.HasExited) { break }
        Start-Sleep -Milliseconds 400
    }
    if (-not (Test-BuffettResearchSite)) {
        Get-Content -LiteralPath 'logs\server.log' -Tail 12
        throw 'Research site did not start. See logs\server.log.'
    }
    $proc.Id | Set-Content -LiteralPath 'logs\app.pid'
}
Write-Output "Buffett AI  $url"
if (-not $NoBrowser) { Start-Process $url }
