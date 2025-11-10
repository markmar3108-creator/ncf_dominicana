# -*- coding: utf-8 -*-
from odoo import models, fields, api
import re

class AccountMove(models.Model):
    _inherit = 'account.move'

    ncf_number = fields.Char(
        string='NCF',
        copy=False,
        tracking=True,
        help='Número de Comprobante Fiscal de la DGII',
        store=True
    )

    use_ncf = fields.Boolean(
        string='Usar NCF',
        default=False,
        help='Marcar para usar NCF en esta factura',
        store=True
    )

    @api.onchange('use_ncf')
    def _onchange_use_ncf(self):
        """Cuando se cambia el checkbox"""
        if self.use_ncf:
            # Si se activa y no hay NCF, generar uno
            if not self.ncf_number:
                self.ncf_number = self._get_next_ncf_number()
        else:
            # Si se desactiva, borrar NCF
            self.ncf_number = False
            # Limpiar ref también
            if self.ref and 'NCF:' in self.ref:
                parts = self.ref.split('NCF:')
                if len(parts) > 1:
                    after_ncf = parts[1].split('  ', 1)
                    self.ref = after_ncf[1].strip() if len(after_ncf) > 1 else ''

    @api.onchange('ncf_number')
    def _onchange_ncf_number(self):
        """Actualizar ref cuando se modifica NCF manualmente"""
        if self.ncf_number and self.use_ncf:
            current_ref = self.ref or ''
            if 'NCF:' in current_ref:
                parts = current_ref.split('NCF:')
                if len(parts) > 1:
                    after_ncf = parts[1].split('  ', 1)
                    current_ref = after_ncf[1] if len(after_ncf) > 1 else ''

            if current_ref and current_ref.strip():
                self.ref = f"NCF: {self.ncf_number}  {current_ref.strip()}"
            else:
                self.ref = f"NCF: {self.ncf_number}"

    def _get_next_ncf_number(self):
        """Obtener el siguiente número NCF disponible POR COMPAÑÍA"""
        # Determinar la compañía a usar
        company_id = self.company_id.id if self.company_id else self.env.company.id

        # Buscar el último NCF numérico usado EN ESTA COMPAÑÍA
        last_ncf = self.search([
            ('ncf_number', '!=', False),
            ('ncf_number', '!=', ''),
            ('company_id', '=', company_id)  # Filtrar por compañía específica
        ], order='create_date desc, id desc', limit=10)

        max_number = 0
        for invoice in last_ncf:
            # Extraer solo los números del NCF
            numbers = re.findall(r'\d+', invoice.ncf_number or '')
            if numbers:
                # Tomar el último grupo de números
                try:
                    num = int(numbers[-1])
                    if num > max_number:
                        max_number = num
                except:
                    pass

        # Siguiente número
        next_number = max_number + 1
        return f"B{str(next_number).zfill(10)}"

    @api.model
    def default_get(self, fields_list):
        """Asignar NCF automático SOLO si use_ncf está activo"""
        defaults = super().default_get(fields_list)

        if self._context.get('default_move_type') in ['out_invoice', 'out_refund']:
            # Solo generar NCF si use_ncf es True
            if 'use_ncf' in fields_list and defaults.get('use_ncf', False) is True:
                if 'ncf_number' in fields_list and not defaults.get('ncf_number'):
                    # Crear un registro temporal con la compañía correcta para generar el NCF
                    temp_record = self.new({
                        'company_id': defaults.get('company_id', self.env.company.id)
                    })
                    defaults['ncf_number'] = temp_record._get_next_ncf_number()

        return defaults

    @api.model_create_multi
    def create(self, vals_list):
        """Al crear factura, asignar NCF SOLO si use_ncf está activo"""
        for vals in vals_list:
            # Solo generar NCF si:
            # 1. Es factura de cliente
            # 2. use_ncf está activo (True)
            # 3. No tiene NCF asignado
            if vals.get('move_type') in ['out_invoice', 'out_refund']:
                # IMPORTANTE: Verificar que use_ncf sea True
                if vals.get('use_ncf', False) is True and not vals.get('ncf_number'):
                    # Crear registro temporal con la compañía correcta
                    temp_record = self.new({
                        'company_id': vals.get('company_id', self.env.company.id)
                    })
                    vals['ncf_number'] = temp_record._get_next_ncf_number()
                # Si use_ncf es False, asegurar que no haya NCF
                elif vals.get('use_ncf') is False:
                    vals['ncf_number'] = False

            # Solo actualizar ref si realmente hay NCF
            if vals.get('ncf_number'):
                ncf = vals['ncf_number']
                current_ref = vals.get('ref', '')
                if current_ref and 'NCF:' not in current_ref:
                    vals['ref'] = f"NCF: {ncf}  {current_ref}"
                elif not current_ref:
                    vals['ref'] = f"NCF: {ncf}"

        return super().create(vals_list)

    def write(self, vals):
        """Al guardar cambios, actualizar ref si se modifica NCF o use_ncf"""
        # Si se cambia use_ncf
        if 'use_ncf' in vals:
            if vals['use_ncf'] is False:
                # Si se desactiva use_ncf, borrar NCF
                vals['ncf_number'] = False
                # Limpiar ref
                for record in self:
                    current_ref = record.ref or ''
                    if 'NCF:' in current_ref:
                        parts = current_ref.split('NCF:')
                        if len(parts) > 1:
                            after_ncf = parts[1].split('  ', 1)
                            vals['ref'] = after_ncf[1].strip() if len(after_ncf) > 1 else ''
            elif vals['use_ncf'] is True:
                # Si se activa use_ncf y no hay NCF, generar uno
                for record in self:
                    if not record.ncf_number and record.state == 'draft':
                        vals['ncf_number'] = record._get_next_ncf_number()

        # Si se modifica NCF
        if 'ncf_number' in vals:
            for record in self:
                ncf = vals.get('ncf_number')
                current_ref = record.ref or ''

                # Limpiar NCF anterior del ref si existe
                if 'NCF:' in current_ref:
                    parts = current_ref.split('NCF:')
                    if len(parts) > 1:
                        after_ncf = parts[1].split('  ', 1)
                        current_ref = after_ncf[1] if len(after_ncf) > 1 else ''

                # Si hay nuevo NCF, agregarlo
                if ncf:
                    if current_ref and current_ref.strip():
                        vals['ref'] = f"NCF: {ncf}  {current_ref.strip()}"
                    else:
                        vals['ref'] = f"NCF: {ncf}"
                else:
                    # Si no hay NCF, dejar ref limpio
                    vals['ref'] = current_ref.strip() if current_ref else ''

        return super().write(vals)
