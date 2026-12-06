from odoo import SUPERUSER_ID, api

from odoo.addons.smart_school.sample_content import create_division_science_content


def migrate(cr, version):
    create_division_science_content(api.Environment(cr, SUPERUSER_ID, {}))
