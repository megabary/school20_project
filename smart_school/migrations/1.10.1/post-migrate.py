from odoo import api, SUPERUSER_ID


def migrate(cr, version):
    """ Reload the Arabic translations over the old ones: an upgrade keeps the translation of
    a changed sentence (the landing page still said "grade six" after 1.10.0). """
    env = api.Environment(cr, SUPERUSER_ID, {})
    langs = [code for code, _name in env['res.lang'].get_installed() if code.startswith('ar')]
    if langs:
        env['ir.module.module']._load_module_terms(['smart_school'], langs, overwrite=True)
