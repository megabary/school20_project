#!/bin/bash
# Dump a local database (SQL + filestore) into a zip the Docker stack can
# restore. Usage: tools/export_for_server.sh [database]   (default: school20)
set -euo pipefail

db="${1:-school20}"
workspace="$(cd "$(dirname "$0")/../.." && pwd)"
out_dir="$HOME/odoo20_backups"
out="$out_dir/${db}_transfer_$(date +%Y%m%d_%H%M%S).zip"
mkdir -p "$out_dir"

"$workspace/venv/bin/python" "$workspace/odoo/odoo-bin" db \
    -c "$workspace/odoo.conf" dump "$db" "$out"
chmod 600 "$out"
ls -lh "$out"
echo "Copy it to the server as ${db}.zip: see deploy/README.md, 'Moving an existing database'."
