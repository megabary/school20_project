from odoo import SUPERUSER_ID, api

from odoo.addons.smart_school.sample_content import create_social_studies_content


def migrate(cr, version):
    create_social_studies_content(api.Environment(cr, SUPERUSER_ID, {}))
