param([Parameter(Mandatory=$true)][string]$Cve)
$path = Join-Path (Split-Path -Parent $PSScriptRoot) "cases/$($Cve.ToUpperInvariant())/compose.yml"
if (!(Test-Path -LiteralPath $path)) { throw "Unknown CVE: $Cve" }
docker compose -f $path --profile vulnerable --profile fixed down
if ($LASTEXITCODE -ne 0) { throw 'Compose stop failed' }
