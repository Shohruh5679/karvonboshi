#!/usr/bin/env bash
set -euo pipefail
# Run from project root on a Linux deployment host with AWS CLI credentials.
: "${BACKUP_BUCKET:?Set an encrypted private S3 backup bucket}"
task_stamp=$(date -u +%Y%m%dT%H%M%SZ)
task_key="postgres/${task_stamp}.dump"
task_file=$(mktemp)
trap 'rm -f -- "$task_file"' EXIT
chmod 600 "$task_file"
docker compose -f docker-compose.prod.yml exec -T db \
  sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" --format=custom --no-owner --no-acl' > "$task_file"
test -s "$task_file"
aws s3 cp "$task_file" "s3://${BACKUP_BUCKET}/${task_key}" --sse AES256 --only-show-errors
aws s3api head-object --bucket "$BACKUP_BUCKET" --key "$task_key" --query ContentLength --output text
printf 'Backup uploaded: %s\n' "$task_key"
