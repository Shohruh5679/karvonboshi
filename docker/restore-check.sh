#!/usr/bin/env bash
set -euo pipefail
# Uses a new disposable container; never restores over the running database.
: "${BACKUP_BUCKET:?required}"
: "${BACKUP_KEY:?required}"
task_container="karvonboshi-restore-$(date +%s)-$$"
task_file=$(mktemp)
trap 'docker rm -f "$task_container" >/dev/null 2>&1 || true; rm -f -- "$task_file"' EXIT
chmod 600 "$task_file"
aws s3 cp "s3://${BACKUP_BUCKET}/${BACKUP_KEY}" "$task_file" --only-show-errors
docker run --detach --name "$task_container" --network none \
  -e POSTGRES_HOST_AUTH_METHOD=trust -e POSTGRES_DB=restore_check postgis/postgis:16-3.4 >/dev/null
for attempt in $(seq 1 60); do
  if docker exec "$task_container" pg_isready -U postgres -d restore_check >/dev/null; then break; fi
  sleep 1
done
docker exec -i "$task_container" pg_restore -U postgres -d restore_check --exit-on-error --no-owner --no-acl < "$task_file"
docker exec "$task_container" psql -U postgres -d restore_check -v ON_ERROR_STOP=1 \
  -c 'SELECT count(*) AS migration_count FROM django_migrations;'
printf 'Isolated restore succeeded.\n'
