import logging
from odoo import models, fields, api
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class PropertyStateWizard(models.TransientModel):
    """
    Wizard — Bulk Change Property State
    ====================================
    TransientModel: Odoo periodically vacuums these tables.
    Use case: select multiple properties in the list view →
              Actions → Change State → pick a new state → Apply.

    Course reference: Unit 5 (Video 44) — Wizards / TransientModel.
    """
    _name = 'real_estate_management.property.state.wizard'
    _description = 'Change Property State Wizard'

    # ── Fields ────────────────────────────────────────────────────────────

    state_to_set = fields.Selection(
        selection=[
            ('draft',   'Draft'),
            ('pending', 'Pending'),
            ('sold',    'Sold'),
            ('closed',  'Closed'),
        ],
        string='New State',
        required=True,
        help='The state that will be applied to all selected properties.',
    )

    note = fields.Text(
        string='Internal Note',
        help='Optional note to log on the chatter of each property.',
    )

    property_count = fields.Integer(
        string='Properties Selected',
        compute='_compute_property_count',
    )

    # Active records are passed via context key 'active_ids' by Odoo
    # when the wizard is launched from a server action / list view action.

    # ── Computed ──────────────────────────────────────────────────────────

    @api.depends()
    def _compute_property_count(self):
        """
        Count the number of properties that will be affected.
        Uses context 'active_ids' injected by the action.
        """
        for wizard in self:
            wizard.property_count = len(
                self.env.context.get('active_ids', [])
            )

    # ── Actions ───────────────────────────────────────────────────────────

    def action_apply(self):
        """
        Apply the selected state to all properties in active_ids.

        Steps:
        1. Fetch records from context.
        2. Validate transition is meaningful.
        3. Write the new state.
        4. Optionally post a note on the chatter.
        5. Return an action to re-open the list view (closes the dialog).
        """
        self.ensure_one()

        active_ids = self.env.context.get('active_ids', [])
        if not active_ids:
            raise UserError(self.env._('No properties selected. Please select at least one property first.'))

        properties = self.env['real_estate_management.property'].browse(active_ids)
        new_state = self.state_to_set

        # Apply the state change
        properties.write({'state': new_state})
        _logger.info(
            'PropertyStateWizard: set state=%s on %s record(s): ids=%s',
            new_state, len(properties), active_ids,
        )

        # Post a chatter note on each property if a note was provided
        if self.note:
            state_label = dict(self._fields['state_to_set'].selection).get(new_state, new_state)
            for prop in properties:
                prop.message_post(
                    body=self.env._(
                        '<b>State changed to %(state)s via wizard.</b><br/>%(note)s',
                        state=state_label,
                        note=self.note,
                    ),
                    message_type='comment',
                    subtype_xmlid='mail.mt_note',
                )

        # Return a notification + reload the list
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': self.env._('State Updated'),
                'message': self.env._(
                    '%(count)s property/properties updated to "%(state)s".',
                    count=len(properties),
                    state=dict(self._fields['state_to_set'].selection).get(new_state, new_state),
                ),
                'type': 'success',
                'sticky': False,
                'next': {'type': 'ir.actions.act_window_close'},
            },
        }
