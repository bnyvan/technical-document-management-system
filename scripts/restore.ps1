param([Parameter(Mandatory=$true)][string]$Source,[switch]$ConfirmReplace)
$ErrorActionPreference='Stop'
if (!$ConfirmReplace) { throw 'Restore replaces current data. Back up first; specify -ConfirmReplace.' }
if (!(Test-Path "$Source/database.dump") -or !(Test-Path "$Source/vault.tar.gz")) { throw 'Backup incomplete' }
function dc { docker compose @args; if ($LASTEXITCODE -ne 0) { throw 'Docker command failed; keep app stopped and recover from backup' } }
dc stop tdms
dc cp "$Source/database.dump" db:/tmp/tdms-restore.dump
dc exec -T db pg_restore -U tdms -d tdms --clean --if-exists --single-transaction --exit-on-error /tmp/tdms-restore.dump
dc run --rm --no-deps -v "${PWD}/${Source}:/backup:ro" --entrypoint sh tdms -c 'find /app/data -mindepth 1 -maxdepth 1 -exec rm -rf {} + && tar -xzf /backup/vault.tar.gz -C /app/data'
dc start tdms
