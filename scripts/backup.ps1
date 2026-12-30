param([string]$Destination = "backup-$(Get-Date -Format yyyyMMdd-HHmmss)")
$ErrorActionPreference='Stop'
function dc { docker compose @args; if ($LASTEXITCODE -ne 0) { throw 'Docker command failed' } }
New-Item -ItemType Directory -Path $Destination -ErrorAction Stop | Out-Null
try {
 dc stop tdms
 dc exec -T db pg_dump -U tdms -d tdms -Fc -f /tmp/tdms-backup.dump
 dc cp db:/tmp/tdms-backup.dump "$Destination/database.dump"
 dc run --rm --no-deps -v "${PWD}/${Destination}:/backup" --entrypoint tar tdms -czf /backup/vault.tar.gz -C /app/data .
} finally { dc start tdms }
