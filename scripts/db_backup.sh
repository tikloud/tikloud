#!/usr/bin/env bash
#
# Create a PostgreSQL backup using pg_dump's custom format.
#
# Usage:
#   DATABASE_URL=postgres://user:pass@host:5432/db ./scripts/db_backup.sh
#   ./scripts/db_backup.sh            # falls back to `docker compose exec db`
#
# Environment:
#   DATABASE_URL  Connection string. When unset, the compose `db` service is used.
#   BACKUP_DIR    Output directory. Defaults to <repo>/backups.
#   POSTGRES_USER / POSTGRES_DB  Compose fallback credentials.

set -euo pipefail

umask 077

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
backup_dir="${BACKUP_DIR:-${repo_root}/backups}"
timestamp="$(date -u +%Y%m%dT%H%M%SZ)"
output="${backup_dir}/tikloud-${timestamp}.dump"

mkdir -p "${backup_dir}"

if [[ -n "${DATABASE_URL:-}" ]]; then
  pg_dump \
    --format=custom \
    --no-owner \
    --no-privileges \
    --file="${output}" \
    "${DATABASE_URL}"
else
  (
    cd "${repo_root}"
    docker compose exec -T db \
      pg_dump \
      --format=custom \
      --no-owner \
      --no-privileges \
      --username="${POSTGRES_USER:-tikloud}" \
      --dbname="${POSTGRES_DB:-tikloud}"
  ) >"${output}"
fi

echo "Backup written to ${output}"
