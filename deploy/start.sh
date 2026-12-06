#!/bin/bash
# Container entrypoint: writes the Odoo config from environment variables,
# creates the school database on first start, then upgrades smart_school and
# serves it on every start.
set -euo pipefail

: "${ODOO_DB:=school20}"
: "${DB_HOST:=db}"
: "${DB_PORT:=5432}"
: "${DB_USER:=odoo}"
: "${DB_PASSWORD:?Set DB_PASSWORD (the PostgreSQL password)}"
: "${ODOO_MASTER_PASSWORD:?Set ODOO_MASTER_PASSWORD}"
: "${ODOO_LANG:=ar_001}"
# The Python snippets below read these from the environment.
export ODOO_DB DB_HOST DB_PORT DB_USER DB_PASSWORD ODOO_LANG

if [[ ! "$ODOO_DB" =~ ^[A-Za-z0-9_.-]+$ ]]; then
    echo "ODOO_DB may only contain letters, digits, '_', '.' and '-'" >&2
    exit 1
fi

export ODOO_RC=/etc/odoo/odoo.conf
cat > "$ODOO_RC" <<CONF
[options]
addons_path = /opt/school-addons
data_dir = /var/lib/odoo
db_host = ${DB_HOST}
db_port = ${DB_PORT}
db_user = ${DB_USER}
db_password = ${DB_PASSWORD}
db_name = ${ODOO_DB}
dbfilter = ^${ODOO_DB}\$
list_db = False
admin_passwd = ${ODOO_MASTER_PASSWORD}
proxy_mode = True
CONF
chmod 600 "$ODOO_RC"

# Anything other than the default command (e.g. "bash") runs as is.
if [[ $# -gt 0 && "$1" != "odoo" ]]; then
    exec "$@"
fi

wait-for-psql.py --timeout=60

db_exists() {
    python3 - <<'PY'
import os
import psycopg2
conn = psycopg2.connect(host=os.environ['DB_HOST'], port=os.environ['DB_PORT'],
                        user=os.environ['DB_USER'], password=os.environ['DB_PASSWORD'],
                        dbname='postgres')
with conn, conn.cursor() as cr:
    cr.execute("SELECT 1 FROM pg_database WHERE datname = %s", (os.environ['ODOO_DB'],))
    print('yes' if cr.fetchone() else 'no')
conn.close()
PY
}

set_admin_password() {
    : "${ODOO_ADMIN_PASSWORD:?Set ODOO_ADMIN_PASSWORD}"
    odoo shell -d "$ODOO_DB" --no-http <<'PY'
import os
admin = env.ref('base.user_admin')
vals = {'password': os.environ['ODOO_ADMIN_PASSWORD']}
if os.environ.get('SET_ADMIN_LANG'):
    vals['lang'] = os.environ['ODOO_LANG']
admin.write(vals)
env.cr.commit()
PY
}

# Restore a dump made by tools/export_for_server.sh, if one was copied to
# /var/lib/odoo/restore/<ODOO_DB>.zip. An existing database is replaced only
# when ODOO_RESTORE_REPLACE=yes.
restore_dir=/var/lib/odoo/restore
mkdir -p "$restore_dir"
restore_file="$restore_dir/${ODOO_DB}.zip"
if [[ -f "$restore_file" ]]; then
    if [[ "$(db_exists)" == "yes" && "${ODOO_RESTORE_REPLACE:-}" != "yes" ]]; then
        echo "WARNING: $restore_file found but database ${ODOO_DB} exists;" \
             "set ODOO_RESTORE_REPLACE=yes to replace it. Skipping restore." >&2
    else
        echo "Restoring ${ODOO_DB} from $restore_file..."
        odoo db -c "$ODOO_RC" load --force --move "$ODOO_DB" "$restore_file"
        mv "$restore_file" "$restore_dir/${ODOO_DB}.restored-$(date +%Y%m%d_%H%M%S).zip"
        # The local admin password must not reach a public server.
        set_admin_password
        echo "Restore done."
    fi
fi

if [[ "$(db_exists)" == "no" ]]; then
    echo "Creating database ${ODOO_DB} with smart_school..."
    : "${ODOO_ADMIN_PASSWORD:?Set ODOO_ADMIN_PASSWORD to create the database}"
    odoo -d "$ODOO_DB" -i smart_school --load-language "$ODOO_LANG" --stop-after-init
    # A new database's admin password is "admin": replace it at once.
    SET_ADMIN_LANG=1 set_admin_password
fi

# Upgrade the module to the code in this image, then serve.
exec odoo -d "$ODOO_DB" -u smart_school
