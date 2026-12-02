param(
    [Parameter(Mandatory=$true)][string]$Cve,
    [ValidateSet('vulnerable','fixed','both')][string]$Mode = 'both'
)
$ErrorActionPreference = 'Stop'
$cveName = $Cve.ToUpperInvariant()
& python (Join-Path $PSScriptRoot 'host_lab.py') stop $cveName $Mode
if ($LASTEXITCODE -ne 0) { throw 'Host Tomcat stop failed' }