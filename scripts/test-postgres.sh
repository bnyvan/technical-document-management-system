#!/usr/bin/env bash
set -euo pipefail
# Isolated project and database; never use the live TDMS database.
project=tdms-test-$(date +%s)-$$
trap 'docker compose -p "$project" -f tests/compose.yml down -v' EXIT
docker compose -p "$project" -f tests/compose.yml up -d --wait db
docker compose -p "$project" -f tests/compose.yml run --rm --build tests
