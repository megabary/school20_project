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

db_exists=$(python3 - <<'PY'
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
)

if [[ "$db_exists" == "no" ]]; then
    : "${ODOO_ADMIN_PASSWORD:?Set ODOO_ADMIN_PASSWORD to create the database}"
    echo "Creating database ${ODOO_DB} with smart_school..."
    odoo -d "$ODOO_DB" -i smart_school --load-language "$ODOO_LANG" --stop-after-init
    # A new database's admin password is "admin": replace it at once.
    odoo shell -d "$ODOO_DB" --no-http <<'PY'
import os
admin = env.ref('base.user_admin')
admin.write({'password': os.environ['ODOO_ADMIN_PASSWORD'], 'lang': os.environ['ODOO_LANG']})
env.cr.commit()
PY
fi

# Upgrade the module to the code in this image, then serve.
exec odoo -d "$ODOO_DB" -u smart_school
