import logging
import requests
from odoo import models, fields, api
from odoo.exceptions import UserError, ValidationError
from dateutil.relativedelta import relativedelta


_logger = logging.getLogger(__name__)


class Property(models.Model):
    _name = 'real_estate_management.property'  #Important
    _description = 'Property'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    # ── Reference (auto-sequence) ──
    ref = fields.Char(
        string='Reference',
        readonly=True,
        copy=False,
        default='New',
    )

    # ── Basic Info ──
    name = fields.Char(string='Title', required=True, tracking=True)
    active = fields.Boolean(string='Active', default=True)
    description = fields.Text(string='Description')
    postcode = fields.Char(string='Postcode')
    date_availability = fields.Date(
        tracking=True,
        string='Available From',
        default=lambda self: fields.Date.today() + relativedelta(months=3),
        copy=False,
    )
    expected_selling_date = fields.Date(tracking=True)
    is_late = fields.Boolean(
        string='Is Late',
        compute='_compute_is_late',
        store=True,
    )

    # ── Pricing ──
    currency_id = fields.Many2one(
        'res.currency',
        string='Currency',
        default=lambda self: self.env.company.currency_id,
    )
    expected_price = fields.Monetary(
        string='Expected Price',
        currency_field='currency_id',
        default=0.0,
        tracking=True,
    )
    selling_price = fields.Monetary(
        string='Selling Price',
        currency_field='currency_id',
        default=0.0,
        copy=False,
        tracking=True,
    )
    best_offer = fields.Monetary(
        string='Best Offer',
        compute='_compute_best_offer',
        store=True,
        currency_field='currency_id',
    )
    diff_price = fields.Monetary(
        string='Difference Price',
        compute='_compute_diff_price',
        store=True,
        currency_field='currency_id',
    )

    # ── Bedroom Lines ──
    line_ids = fields.One2many(
        'real_estate_management.property.line',
        'property_id',
        string='Lines',
    )

    # ── Physical Attributes ──
    bedrooms = fields.Integer(string='Bedrooms', default=2)
    living_area = fields.Integer(string='Living Area (m²)')
    facades = fields.Integer(string='Facades')
    total_area = fields.Integer(
        string='Total Area (m²)',
        compute='_compute_total_area',
        store=True,
    )

    # ── Garden & Garage ──
    garage = fields.Boolean(string='Garage')
    garden = fields.Boolean(string='Garden')
    garden_area = fields.Integer(string='Garden Area (m²)')
    garden_orientation = fields.Selection(
        [
            ('north', 'North'),
            ('south', 'South'),
            ('east',  'East'),
            ('west',  'West'),
        ],
        string='Garden Orientation',
    )

    # ── Status ──
    state = fields.Selection(
        [
            ('draft',   'Draft'),
            ('pending', 'Pending'),
            ('sold',    'Sold'),
            ('closed',  'Closed'),
        ],
        default='draft',
        string='Status',
        required=True,
        copy=False,
        tracking=True,
    )

    # ── Relations ──
    property_type_id = fields.Many2one(
        'real_estate_management.property.type',
        string='Property Type',
    )
    salesperson_id = fields.Many2one(
        'res.users',
        string='Salesperson',
        default=lambda self: self.env.user,
        tracking=True,
    )
    partner_id = fields.Many2one(
        'res.partner',
        string='Buyer',
        copy=False,
        ondelete='set null',
        tracking=True,
    )
    owner_id = fields.Many2one(
        'real_estate_management.owner',
        string='Owner',
        tracking=True,
        ondelete='set null',
    )
    owner_address = fields.Char(
        related='owner_id.address',
        string='Owner Address',
    )
    owner_phone = fields.Char(
        related='owner_id.phone',
        string='Owner Phone',
    )
    tag_ids = fields.Many2many('real_estate_management.property.tag', string='Tags')
    offer_ids = fields.One2many(
        'real_estate_management.property.offer',
        'property_id',
        string='Offers',
    )

    # ── Sales & Accounting ──
    sale_order_ids = fields.One2many(
        'sale.order',
        'property_id',
        string='Quotations / Sales Orders',
    )
    sale_order_count = fields.Integer(
        string='Sales Order Count',
        compute='_compute_sale_order_count',
    )
    invoice_ids = fields.One2many(
        'account.move',
        'property_id',
        string='Invoices',
        domain=[('move_type', 'in', ('out_invoice', 'out_refund'))],
    )
    invoice_count = fields.Integer(
        string='Invoice Count',
        compute='_compute_invoice_count',
    )

    # ═══════════════════════════════════════════
    #  CREATE  (auto-sequence for ref)
    # ═══════════════════════════════════════════

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('ref') or vals['ref'] == 'New':
                vals['ref'] = (
                    self.env['ir.sequence'].next_by_code(
                        'real_estate_management.property') or 'New'
                )
        return super().create(vals_list)

    # ═══════════════════════════════════════════
    #  COMPUTED METHODS
    # ═══════════════════════════════════════════

    @api.depends('expected_price', 'selling_price')
    def _compute_diff_price(self):
        for rec in self:
            rec.diff_price = rec.expected_price - rec.selling_price

    @api.depends('living_area', 'garden_area')
    def _compute_total_area(self):
        for prop in self:
            prop.total_area = (prop.living_area or 0) + (prop.garden_area or 0)

    @api.depends('offer_ids.price')
    def _compute_best_offer(self):
        for prop in self:
            prop.best_offer = max(prop.offer_ids.mapped('price'), default=0.0)

    @api.depends('sale_order_ids')
    def _compute_sale_order_count(self):
        for prop in self:
            prop.sale_order_count = len(prop.sale_order_ids)

    @api.depends('invoice_ids')
    def _compute_invoice_count(self):
        for prop in self:
            prop.invoice_count = len(prop.invoice_ids)

    @api.depends('expected_selling_date')
    def _compute_is_late(self):
        today = fields.Date.today()
        for prop in self:
            prop.is_late = bool(
                prop.expected_selling_date
                and prop.expected_selling_date < today
            )

    # ═══════════════════════════════════════════
    #  CONSTRAINTS
    # ═══════════════════════════════════════════

    @api.constrains('expected_price')
    def _check_expected_price(self):
        for prop in self:
            if prop.expected_price < 0:
                raise ValidationError(self.env._('Expected price cannot be negative.'))

    @api.constrains('selling_price', 'expected_price')
    def _check_selling_price(self):
        for prop in self:
            if prop.selling_price < 0:
                raise ValidationError(self.env._('Selling price cannot be negative.'))
            if (
                prop.selling_price > 0
                and prop.expected_price > 0
                and prop.selling_price < prop.expected_price * 0.9
            ):
                raise ValidationError(
                    self.env._('Selling price cannot be lower than 90% of the expected price.')
                )

    # ═══════════════════════════════════════════
    #  ONCHANGE
    # ═══════════════════════════════════════════

    @api.onchange('garden')
    def _onchange_garden(self):
        if self.garden:
            self.garden_area = 10
            self.garden_orientation = 'north'
        else:
            self.garden_area = 0
            self.garden_orientation = False

    # ═══════════════════════════════════════════
    #  STATE TRANSITIONS
    # ═══════════════════════════════════════════

    def action_set_pending(self):
        for prop in self:
            if prop.state != 'draft':
                raise UserError(
                    self.env._(f"Only Draft properties can be set to Pending (current: {prop.state}).")
                )
            prop.state = 'pending'

    def action_reset_draft(self):
        for prop in self:
            if prop.state != 'pending':
                raise UserError(
                    self.env._(f"Only Pending properties can be reset to Draft (current: {prop.state}).")
                )
            prop.write({
                'state': 'draft',
                'selling_price': 0.0,
                'partner_id': False,
            })

    def action_sold(self):
        for prop in self:
            if prop.state != 'pending':
                raise UserError(
                    self.env._(f"Only Pending properties can be marked as Sold (current: {prop.state}).")
                )
            prop.write({'state': 'sold'})
            _logger.info(
                "Property '%s' [%s] marked as SOLD — price=%s, buyer=%s",
                prop.name,
                prop.ref,
                prop.selling_price or 0,
                prop.partner_id.name if prop.partner_id else 'N/A',
            )

    def action_close(self):
        for prop in self:
            if prop.state != 'sold':
                raise UserError(
                    self.env._(f"Only Sold properties can be Closed (current: {prop.state}).")
                )
            prop.state = 'closed'

    # ═══════════════════════════════════════════
    #  QUOTATION / INVOICE HELPERS
    # ═══════════════════════════════════════════

    def _get_property_sale_product(self):
        product = self.env.ref(
            'real_estate_management.product_property_service', raise_if_not_found=False)
        if not product:
            product = self.env['product.product'].search(
                [('sale_ok', '=', True)], limit=1
            )
        if not product:
            raise UserError(
                self.env._('No sales product found. Please create a sellable product first.')
            )
        return product


    def get_properties(self):
        """Call GET /v1/properties and print every attribute from the API response."""
        self.ensure_one()
        base_url = self.env['ir.config_parameter'].sudo().get_param(
            'web.base.url', 'http://127.0.0.1:8069'
        )
        url = f'{base_url.rstrip("/")}/v1/properties'
        params = {
            'limit': 80,
            'offset': 0,
            'order': 'id desc',
        }
        if self.state:
            params['state'] = self.state
        if self.postcode:
            params['postcode'] = self.postcode

        try:
            response = requests.get(url, params=params, timeout=30)
        except requests.RequestException as exc:
            _logger.exception('Failed to call properties API')
            raise UserError(
                self.env._('Failed to call properties API: %s') % exc
            ) from exc

        print('=' * 60)
        print(f'GET {response.url}')
        print(f'Status Code: {response.status_code}')
        print(f'Raw Content: {response.content}')

        try:
            payload = response.json()
        except ValueError as exc:
            raise UserError(
                self.env._('Invalid JSON response from properties API.')
            ) from exc

        print(f'JSON Response: {payload}')

        if not payload.get('success'):
            message = payload.get('message', self.env._('Unknown API error'))
            print(f'API Error: {message}')
            raise UserError(self.env._('Properties API error: %s') % message)

        meta_keys = ('count', 'domain', 'filters', 'order', 'limit', 'offset')
        print('\n--- Response Meta ---')
        for key in meta_keys:
            print(f'  {key}: {payload.get(key)}')

        properties = payload.get('data', [])
        print(f'\n--- Properties ({len(properties)}) ---')
        for index, prop in enumerate(properties, start=1):
            print(f'\nProperty #{index}')
            for key, value in sorted(prop.items()):
                print(f'  {key}: {value}')

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': self.env._('Properties API'),
                'message': self.env._(
                    'Fetched %(count)s properties. Details were printed in the server log.',
                    count=payload.get('count', 0),
                ),
                'type': 'success',
                'sticky': False,
            },
        }








    def _prepare_sale_order_line_vals(self):
        self.ensure_one()
        price = self.selling_price or self.best_offer or self.expected_price
        product = self._get_property_sale_product()
        description = self.name or 'Property'
        if self.postcode:
            description = f'{description} ({self.postcode})'
        return {
            'product_id': product.id,
            'name': description,
            'product_uom_qty': 1.0,
            'price_unit': price,
        }

    def action_create_quotation(self):
        self.ensure_one()
        if not self.partner_id:
            raise UserError(
                self.env._('Set a Buyer on the property before creating a quotation.')
            )
        order = self.env['sale.order'].create({
            'partner_id': self.partner_id.id,
            'property_id': self.id,
            'user_id': self.salesperson_id.id or self.env.uid,
            'origin': self.name,
            'order_line': [(0, 0, self._prepare_sale_order_line_vals())],
        })
        return self.action_view_sale_orders(sale_order=order)

    def action_create_customer_invoice(self):
        self.ensure_one()
        if not self.partner_id:
            raise UserError(
                self.env._('Set a Buyer on the property before creating an invoice.')
            )
        price = self.selling_price or self.best_offer or self.expected_price
        if not price:
            raise UserError(
                self.env._('Set a price on the property before creating an invoice.')
            )
        product = self._get_property_sale_product()
        description = self.name or 'Property'
        if self.postcode:
            description = f'{description} ({self.postcode})'
        move = self.env['account.move'].create({
            'move_type': 'out_invoice',
            'partner_id': self.partner_id.id,
            'property_id': self.id,
            'invoice_user_id': self.salesperson_id.id or self.env.uid,
            'invoice_origin': self.name,
            'invoice_line_ids': [(0, 0, {
                'product_id': product.id,
                'name': description,
                'quantity': 1.0,
                'price_unit': price,
            })],
        })
        return self.action_view_invoices(invoice=move)

    def action_view_sale_orders(self, sale_order=False):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id(
            'real_estate_management.action_property_sale_orders'
        )
        action['domain'] = [('property_id', '=', self.id)]
        orders = sale_order or self.sale_order_ids
        if len(orders) == 1:
            action['views'] = [(False, 'form')]
            action['res_id'] = orders.id
        else:
            action['context'] = dict(
                self.env.context,
                default_property_id=self.id,
                default_partner_id=self.partner_id.id,
                default_user_id=self.salesperson_id.id or self.env.uid,
            )
        return action

    def action_view_invoices(self, invoice=False):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id(
            'real_estate_management.action_property_customer_invoices'
        )
        action['domain'] = [
            ('property_id', '=', self.id),
            ('move_type', 'in', ('out_invoice', 'out_refund')),
        ]
        invoices = invoice or self.invoice_ids
        if len(invoices) == 1:
            action['views'] = [(False, 'form')]
            action['res_id'] = invoices.id
        else:
            action['context'] = dict(
                self.env.context,
                default_move_type='out_invoice',
                default_property_id=self.id,
                default_partner_id=self.partner_id.id,
            )
        return action

    # ═══════════════════════════════════════════
    #  CRON
    # ═══════════════════════════════════════════

    @api.model
    def check_expected_selling_date(self):
        """Called daily by cron. Logs all late properties and sends activity reminder."""
        late_props = self.search([
            ('is_late', '=', True),
            ('state', 'not in', ['sold', 'closed']),
        ])
        for prop in late_props:
            _logger.info(
                'Late property: %s [%s] — expected selling date: %s',
                prop.name,
                prop.ref,
                prop.expected_selling_date,
            )
            # Create a To-Do activity for the salesperson if none exists
            existing = self.env['mail.activity'].search([
                ('res_model', '=', self._name),
                ('res_id', '=', prop.id),
                ('activity_type_id.category', '=', 'default'),
            ], limit=1)
            if not existing:
                prop.activity_schedule(
                    'mail.mail_activity_data_todo',
                    summary='Selling date overdue — please follow up',
                    user_id=prop.salesperson_id.id or self.env.uid,
                )

    def action_open_related_owner(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id(
            'real_estate_management.owner_action')
        view_id = self.env.ref('real_estate_management.owner_view_form')
        action['res_id'] = self.owner_id.id
        action['views'] = [(view_id.id, 'form')]
        return action

    def action_print_xlsx_report(self):
        """Print Excel for selected properties (list Actions menu or form button)."""
        if not self:
            raise UserError(self.env._('Please select at least one property to print.'))
        ids = ','.join(str(record.id) for record in self)
        report_name = 'Property Report'
        if len(self) == 1:
            report_name = f'Property Report - {self.name}'
        return {
            'type': 'ir.actions.act_url',
            'url': f'/property/excel/report?ids={ids}',
            'target': 'new',
        }

    def property_xlsx_report(self):
        self.ensure_one()
        return self.action_print_xlsx_report()

# ═══════════════════════════════════════════════════════════════
#  PROPERTY LINE
# ═══════════════════════════════════════════════════════════════


class PropertyLine(models.Model):
    _name = 'real_estate_management.property.line'
    _description = 'Property Bedroom Line'

    property_id = fields.Many2one(
        'real_estate_management.property',
        string='Property',
        required=True,
        ondelete='cascade',
    )
    description = fields.Char(string='Description', required=True)
    area = fields.Float(string='Area (m²)')
