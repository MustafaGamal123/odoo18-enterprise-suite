"""
Unit Tests — real_estate_management.property
==============================
Course Reference: Odoo 18 Course (Videos 15-21, 31-34, Unit 5 Wizard)

Run with:
    python odoo-bin -d <db> --test-enable --stop-after-init -i real_estate_management

Or selectively:
    python odoo-bin -d <db> --test-enable --stop-after-init \
        --test-tags /real_estate_management:PropertyModelTest
"""
from odoo import fields
from odoo.tests.common import TransactionCase
from odoo.exceptions import ValidationError, UserError


class PropertyModelTest(TransactionCase):
    """
    Tests for real_estate_management.property model.

    TransactionCase: each test runs in its own transaction that is
    rolled back after the test — the database is always clean.
    """

    # ── Setup ──────────────────────────────────────────────────────────

    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        # Create a buyer partner
        cls.buyer = cls.env['res.partner'].create({
            'name': 'Test Buyer',
            'email': 'buyer@appone.test',
        })

        # Create a property type
        cls.prop_type = cls.env['real_estate_management.property.type'].create({
            'name': 'Test Villa',
        })

    def _make_prop(self, **kwargs):
        """Helper — create a property with sensible defaults."""
        defaults = {
            'name': 'Test Property',
            'expected_price': 100_000.0,
        }
        defaults.update(kwargs)
        return self.env['real_estate_management.property'].create(defaults)

    # ── Test 1: Basic Creation & Original Test Preserved ───────────────

    def test_01_original_record_values(self):
        """Original test: assertRecordValues on a fully-specified record."""
        today = fields.Date.today()
        prop = self.env['real_estate_management.property'].create({
            'ref': 'PRT1000',
            'name': 'property 1000',
            'description': 'Property 1000 description',
            'postcode': '1010',
            'date_availability': today,
            'bedrooms': 10,
            'expected_price': 10000,
        })
        self.assertRecordValues(prop, [{
            'ref': 'PRT1000',
            'name': 'property 1000',
            'description': 'Property 1000 description',
            'postcode': '1010',
            'bedrooms': 10,
            'expected_price': 10000.0,
            'state': 'draft',
            'active': True,
            'selling_price': 0.0,
            'best_offer': 0.0,
            'diff_price': 10000.0,
            'total_area': 0,
            'sale_order_count': 0,
            'invoice_count': 0,
            'garage': False,
            'garden': False,
            'garden_area': 0,
            'salesperson_id': self.env.user.id,
            'currency_id': self.env.company.currency_id.id,
        }])
        self.assertEqual(prop.date_availability, today)

    # ── Test 2: Auto-Sequence ──────────────────────────────────────────

    def test_02_auto_ref_generated(self):
        """
        Properties created without a manual ref should get an
        auto-generated sequence reference (PROP/YYYY/XXXX).
        """
        prop = self._make_prop(name='Sequence Test')
        self.assertTrue(
            prop.ref and prop.ref != 'New',
            "Expected auto-generated ref, got: %s" % prop.ref,
        )
        self.assertRegex(prop.ref, r'^PROP/\d{4}/\d{4}$')

    # ── Test 3: Default Values ──────────────────────────────────────────

    def test_03_default_state_is_draft(self):
        """Newly created properties must start in 'draft' state."""
        prop = self._make_prop()
        self.assertEqual(prop.state, 'draft')

    def test_04_default_bedrooms_is_2(self):
        """Default bedroom count should be 2."""
        prop = self._make_prop()
        self.assertEqual(prop.bedrooms, 2)

    def test_05_active_by_default(self):
        """Properties should be active (not archived) by default."""
        prop = self._make_prop()
        self.assertTrue(prop.active)

    # ── Test 4: Computed Fields ─────────────────────────────────────────

    def test_06_compute_total_area(self):
        """total_area = living_area + garden_area."""
        prop = self._make_prop(living_area=120, garden_area=30)
        self.assertEqual(prop.total_area, 150)

    def test_07_compute_diff_price(self):
        """diff_price = expected_price - selling_price."""
        prop = self._make_prop(expected_price=200_000.0, selling_price=180_000.0)
        self.assertAlmostEqual(prop.diff_price, 20_000.0, places=2)

    def test_08_compute_best_offer(self):
        """best_offer should equal the highest offer price."""
        prop = self._make_prop()
        self.env['real_estate_management.property.offer'].create([
            {'price': 90_000.0,  'partner_id': self.buyer.id, 'property_id': prop.id},
            {'price': 110_000.0, 'partner_id': self.buyer.id, 'property_id': prop.id},
        ])
        self.assertAlmostEqual(prop.best_offer, 110_000.0, places=2)

    # ── Test 5: onchange Garden ─────────────────────────────────────────

    def test_09_onchange_garden_sets_defaults(self):
        """Enabling garden should set area=10 and orientation=north."""
        prop = self._make_prop()
        prop.garden = True
        prop._onchange_garden()
        self.assertEqual(prop.garden_area, 10)
        self.assertEqual(prop.garden_orientation, 'north')

    def test_10_onchange_garden_clears_on_false(self):
        """Disabling garden should clear area and orientation."""
        prop = self._make_prop(garden=True, garden_area=50, garden_orientation='south')
        prop.garden = False
        prop._onchange_garden()
        self.assertEqual(prop.garden_area, 0)
        self.assertFalse(prop.garden_orientation)

    # ── Test 6: Constraints ─────────────────────────────────────────────

    def test_11_constraint_negative_expected_price(self):
        """Expected price must not be negative — ValidationError expected."""
        with self.assertRaises(ValidationError):
            self._make_prop(expected_price=-1.0)

    def test_12_constraint_selling_price_below_90pct(self):
        """Selling price below 90% of expected price raises ValidationError."""
        prop = self._make_prop(expected_price=100_000.0)
        with self.assertRaises(ValidationError):
            prop.write({'selling_price': 80_000.0})   # 80% < 90%

    def test_13_constraint_selling_price_zero_ok(self):
        """Selling price of 0 (not yet set) must NOT raise any error."""
        prop = self._make_prop(expected_price=100_000.0)
        prop.write({'selling_price': 0.0})             # should not raise

    def test_14_constraint_selling_price_at_90pct_ok(self):
        """Selling price exactly at 90% must NOT raise any error."""
        prop = self._make_prop(expected_price=100_000.0)
        prop.write({'selling_price': 90_000.0})        # exactly 90% → ok

    # ── Test 7: State Transitions ───────────────────────────────────────

    def test_15_set_pending_from_draft(self):
        """action_set_pending() must move Draft → Pending."""
        prop = self._make_prop()
        prop.action_set_pending()
        self.assertEqual(prop.state, 'pending')

    def test_16_set_pending_from_non_draft_raises(self):
        """action_set_pending() on a non-Draft property raises UserError."""
        prop = self._make_prop()
        prop.action_set_pending()
        with self.assertRaises(UserError):
            prop.action_set_pending()   # already pending

    def test_17_sold_from_pending(self):
        """action_sold() must move Pending → Sold."""
        prop = self._make_prop()
        prop.action_set_pending()
        prop.action_sold()
        self.assertEqual(prop.state, 'sold')

    def test_18_sold_from_draft_raises(self):
        """action_sold() on a Draft property raises UserError."""
        prop = self._make_prop()
        with self.assertRaises(UserError):
            prop.action_sold()

    def test_19_reset_draft_clears_buyer_and_price(self):
        """action_reset_draft() resets state and clears buyer + selling price."""
        prop = self._make_prop(expected_price=200_000.0)
        prop.action_set_pending()
        prop.write({'selling_price': 195_000.0, 'partner_id': self.buyer.id})
        prop.action_reset_draft()
        self.assertEqual(prop.state, 'draft')
        self.assertAlmostEqual(prop.selling_price, 0.0)
        self.assertFalse(prop.partner_id)

    def test_20_close_from_sold(self):
        """action_close() must move Sold → Closed."""
        prop = self._make_prop()
        prop.action_set_pending()
        prop.action_sold()
        prop.action_close()
        self.assertEqual(prop.state, 'closed')

    def test_21_close_from_non_sold_raises(self):
        """action_close() on a non-Sold property raises UserError."""
        prop = self._make_prop()
        prop.action_set_pending()
        with self.assertRaises(UserError):
            prop.action_close()

    # ── Test 8: Offer Accept / Refuse ──────────────────────────────────

    def test_22_offer_accept_updates_property(self):
        """
        Accepting an offer must:
          - set selling_price to offer price
          - set partner_id to offer partner
          - move property to 'pending'
          - refuse all other offers
        """
        prop = self._make_prop(expected_price=100_000.0)
        other_buyer = self.env['res.partner'].create({'name': 'Other Buyer'})
        offer_a = self.env['real_estate_management.property.offer'].create(
            {'price': 90_000.0, 'partner_id': self.buyer.id, 'property_id': prop.id})
        offer_b = self.env['real_estate_management.property.offer'].create(
            {'price': 95_000.0, 'partner_id': other_buyer.id, 'property_id': prop.id})

        offer_b.action_accept()

        self.assertEqual(offer_b.status, 'accepted')
        self.assertEqual(offer_a.status, 'refused')
        self.assertEqual(prop.state, 'pending')
        self.assertAlmostEqual(prop.selling_price, 95_000.0)
        self.assertEqual(prop.partner_id, other_buyer)

    def test_23_offer_refuse(self):
        """Refusing an offer sets its status to 'refused'."""
        prop = self._make_prop()
        offer = self.env['real_estate_management.property.offer'].create(
            {'price': 80_000.0, 'partner_id': self.buyer.id, 'property_id': prop.id})
        offer.action_refuse()
        self.assertEqual(offer.status, 'refused')

    # ── Test 9: Wizard (TransientModel) ────────────────────────────────

    def test_24_wizard_bulk_state_change(self):
        """
        Wizard action_apply() must update the state of all active_ids.
        Covers Unit 5 — TransientModel / Wizard pattern.
        """
        props = self.env['real_estate_management.property'].create([
            {'name': 'Wizard Prop A', 'expected_price': 100_000.0},
            {'name': 'Wizard Prop B', 'expected_price': 150_000.0},
        ])
        wizard = (
            self.env['real_estate_management.property.state.wizard']
            .with_context(active_ids=props.ids, active_model='real_estate_management.property')
            .create({'state_to_set': 'pending'})
        )
        wizard.action_apply()

        for prop in props:
            self.assertEqual(prop.state, 'pending',
                             "Expected 'pending' for %s" % prop.name)

    def test_25_wizard_no_active_ids_raises(self):
        """Wizard without active_ids must raise UserError."""
        wizard = (
            self.env['real_estate_management.property.state.wizard']
            .with_context(active_ids=[])
            .create({'state_to_set': 'closed'})
        )
        with self.assertRaises(UserError):
            wizard.action_apply()
