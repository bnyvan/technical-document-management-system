#!/usr/bin/env bash
set -euo pipefail
out=${1:-backup-$(date +%Y%m%d-%H%M%S)}
mkdir "$out"
out=$(cd "$out" && pwd)
docker compose stop tdms
trap 'docker compose start tdms' EXIT
docker compose exec -T db pg_dump -U tdms -d tdms -Fc > "$out/database.dump"
docker compose run --rm --no-deps -T --entrypoint tar tdms -czf - -C /app/data . > "$out/vault.tar.gz"
tar -tzf "$out/vault.tar.gz" >/dev/null
(cd "$out" && shasum -a 256 database.dump vault.tar.gz > SHA256SUMS)
echo "Backup saved: $out"
