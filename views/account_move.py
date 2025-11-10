from odoo import models, fields, api

class AccountMove(models.Model):
    _inherit = 'account.move'
    
    ncf_number = fields.Char(
        string='NCF (Número de Comprobante Fiscal)',
        copy=False,
        tracking=True,
        help='Introduzca el Número de Comprobante Fiscal de la DGII'
    )
