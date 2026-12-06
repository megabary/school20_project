from markupsafe import Markup

from odoo import http
from odoo.http import request


class SchoolLanding(http.Controller):

    @http.route('/smart-school', type='http', auth='public', sitemap=False, readonly=True)
    def landing(self, lang=None, **kwargs):
        """ Public page presenting the system, in Arabic unless ``lang`` asks for English. """
        installed = dict(request.env['res.lang'].get_installed())
        english = lang == 'en' or 'ar_001' not in installed
        request.update_context(lang='en_US' if english else 'ar_001')
        Skill = request.env['school.skill'].sudo()
        skills = Skill.search([('question_ids', '!=', False)])
        return request.render('smart_school.landing_page', {
            'doctype': Markup('<!DOCTYPE html>'),
            'page_title': request.env._("Smart School"),
            'direction': 'ltr' if english else 'rtl',
            'html_lang': 'en' if english else 'ar',
            'switch_url': '/smart-school' if english else '/smart-school?lang=en',
            'switch_label': "العربية" if english else "English",
            'counts': {
                'subjects': len(skills.subject_id),
                'skills': len(skills),
                'questions': request.env['school.question'].sudo().search_count(
                    [('skill_id', 'in', skills.ids)]),
            },
        })
