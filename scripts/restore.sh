#!/usr/bin/env bash
set -euo pipefail
[[ $# == 2 && $2 == --confirm-replace ]] || { echo 'Usage: bash scripts/restore.sh BACKUP --confirm-replace'; exit 2; }
src=$(cd "$1" && pwd)
(cd "$src" && shasum -a 256 -c SHA256SUMS)
tar -tzf "$src/vault.tar.gz" >/dev/null
docker compose stop tdms
# On failure leave app stopped. Restore only trusted backups on disposable instances first.
docker compose exec -T db pg_restore -U tdms -d tdms --clean --if-exists --single-transaction --exit-on-error < "$src/database.dump"
docker compose run --rm --no-deps -T --entrypoint sh tdms -c 'find /app/data -mindepth 1 -maxdepth 1 -exec rm -rf {} + && tar -xzf - -C /app/data' < "$src/vault.tar.gz"
docker compose start tdms
