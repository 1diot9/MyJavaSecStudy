param(
    [Parameter(Mandatory=$true)][string]$Cve,
    [ValidateSet('vulnerable','fixed')][string]$Mode = 'vulnerable',
    [string]$Proxy = ''
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$cveName = $Cve.ToUpperInvariant()
$caseFile = Join-Path $root "cases/$cveName/compose.yml"
if (!(Test-Path -LiteralPath $caseFile)) { throw "Unknown CVE: $Cve" }
$arguments = @((Join-Path $PSScriptRoot 'prepare.py'), $cveName, $Mode)
if ($Proxy) { $arguments += @('--proxy', $Proxy) }
& python @arguments
if ($LASTEXITCODE -ne 0 -and -not $Proxy) {
    Write-Warning 'Direct download failed; retrying via http://127.0.0.1:10808'
    & python (Join-Path $PSScriptRoot 'prepare.py') $cveName $Mode --proxy 'http://127.0.0.1:10808'
}
if ($LASTEXITCODE -ne 0) { throw 'Artifact preparation failed' }
& docker compose -f $caseFile --profile $Mode up -d --build
if ($LASTEXITCODE -ne 0) { throw 'Compose startup failed' }
& docker compose -f $caseFile ps
