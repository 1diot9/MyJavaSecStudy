param(
    [Parameter(Mandatory=$true)][string]$Cve,
    [ValidateSet('vulnerable','fixed','both')][string]$Mode = 'both',
    [string]$Proxy = ''
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$cveName = $Cve.ToUpperInvariant()
$caseFile = Join-Path $root "cases\$cveName\case.json"
if (!(Test-Path -LiteralPath $caseFile)) { throw "Unknown CVE: $Cve" }
$modes = if ($Mode -eq 'both') { @('vulnerable','fixed') } else { @($Mode) }
foreach ($m in $modes) {
    $arguments = @((Join-Path $PSScriptRoot 'prepare.py'), $cveName, $m)
    if ($Proxy) { $arguments += @('--proxy', $Proxy) }
    & python @arguments
    if ($LASTEXITCODE -ne 0 -and -not $Proxy) {
        Write-Warning 'Direct download failed; retrying via http://127.0.0.1:10808'
        & python (Join-Path $PSScriptRoot 'prepare.py') $cveName $m --proxy 'http://127.0.0.1:10808'
    }
    if ($LASTEXITCODE -ne 0) { throw "Artifact preparation failed for $m" }
}
& python (Join-Path $PSScriptRoot 'host_lab.py') start $cveName $Mode
if ($LASTEXITCODE -ne 0) { throw 'Host Tomcat startup failed' }
