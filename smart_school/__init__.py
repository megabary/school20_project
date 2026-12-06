from . import controllers, models
from .sample_content import create_sample_content


def _post_init_hook(env):
    """ Arabic is the primary language of the module: make it available. """
    env['res.lang']._activate_and_install_lang('ar_001')
    # Activating a language only loads the terms of the installed modules, and this one
    # is not marked as such until its hook has run.
    env['ir.module.module']._load_module_terms(['smart_school'], ['ar_001'])
    create_sample_content(env)
