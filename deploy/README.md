# Deploying Smart School with Docker / Portainer

`docker-compose.yml` at the repository root runs PostgreSQL 16 and Odoo 20
with `smart_school` built into the image (`Dockerfile`).

## Variables

| Variable | Required | Default | Purpose |
|---|---|---|---|
| `POSTGRES_PASSWORD` | yes | | PostgreSQL password of user `odoo` |
| `ODOO_MASTER_PASSWORD` | yes | | Odoo master password (the database manager is disabled) |
| `ODOO_ADMIN_PASSWORD` | yes | | Password of the `admin` user, set when the database is created |
| `ODOO_DB` | no | `school20` | Database name |
| `ODOO_LANG` | no | `ar_001` | Language loaded and given to `admin` on creation |
| `ODOO_PORT` | no | `8069` | Host port |

## Portainer

1. Stacks > Add stack > Repository: `https://github.com/megabary/school20_project`,
   reference `refs/heads/main`, compose path `docker-compose.yml`.
2. Add the three required variables under Environment variables.
3. Deploy. The first start creates the database and installs `smart_school`
   (a few minutes; watch the `odoo` container logs).
4. Log in at `http://<server>:<ODOO_PORT>` as `admin` with `ODOO_ADMIN_PASSWORD`.

Every start rebuilds nothing by itself: use "Pull and redeploy" (or GitOps
auto-update) to rebuild the image from `main`. The container then runs
`-u smart_school` before serving, so module upgrades apply automatically.

`ODOO_ADMIN_PASSWORD` is only used when the database is created; change the
password later from Odoo itself.

## Data

Two named volumes: `school-db` (PostgreSQL) and `school-data` (Odoo filestore
and sessions). Removing the stack with its volumes deletes the school data.
