import io

import xlsxwriter
from odoo import http
from odoo.http import content_disposition, request


class XlsxPropertyReport(http.Controller):

    _HEADERS = [
        ('ref', 'Reference'),
        ('name', 'Title'),
        ('state', 'Status'),
        ('active', 'Active'),
        ('property_type_id', 'Property Type'),
        ('postcode', 'Postcode'),
        ('owner_id', 'Owner'),
        ('owner_address', 'Owner Address'),
        ('owner_phone', 'Owner Phone'),
        ('salesperson_id', 'Salesperson'),
        ('partner_id', 'Buyer'),
        ('date_availability', 'Available From'),
        ('expected_selling_date', 'Expected Selling Date'),
        ('expected_price', 'Expected Price'),
        ('best_offer', 'Best Offer'),
        ('selling_price', 'Selling Price'),
        ('diff_price', 'Difference Price'),
        ('bedrooms', 'Bedrooms'),
        ('living_area', 'Living Area (m²)'),
        ('facades', 'Facades'),
        ('garage', 'Garage'),
        ('garden', 'Garden'),
        ('garden_area', 'Garden Area (m²)'),
        ('garden_orientation', 'Garden Orientation'),
        ('total_area', 'Total Area (m²)'),
        ('description', 'Description'),
        ('is_late', 'Is Late'),
        ('sale_order_count', 'Sales Orders'),
        ('invoice_count', 'Invoices'),
    ]

    def _m2o_name(self, record):
        return record.name if record else ''

    def _serialize_row(self, prop):
        return [
            prop.ref or '',
            prop.name or '',
            prop.state or '',
            'Yes' if prop.active else 'No',
            self._m2o_name(prop.property_type_id),
            prop.postcode or '',
            self._m2o_name(prop.owner_id),
            prop.owner_address or '',
            prop.owner_phone or '',
            self._m2o_name(prop.salesperson_id),
            self._m2o_name(prop.partner_id),
            str(prop.date_availability) if prop.date_availability else '',
            str(prop.expected_selling_date) if prop.expected_selling_date else '',
            prop.expected_price or 0.0,
            prop.best_offer or 0.0,
            prop.selling_price or 0.0,
            prop.diff_price or 0.0,
            prop.bedrooms or 0,
            prop.living_area or 0,
            prop.facades or 0,
            'Yes' if prop.garage else 'No',
            'Yes' if prop.garden else 'No',
            prop.garden_area or 0 if prop.garden else 0,
            prop.garden_orientation or '',
            prop.total_area or 0,
            prop.description or '',
            'Yes' if prop.is_late else 'No',
            prop.sale_order_count or 0,
            prop.invoice_count or 0,
        ]

    def _build_workbook(self, properties, report_name):
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet('Properties')

        header_format = workbook.add_format({
            'bold': True,
            'bg_color': '#D3D3D3',
            'border': 1,
            'align': 'center',
            'valign': 'vcenter',
        })
        data_format = workbook.add_format({'border': 1})
        currency_format = workbook.add_format({'num_format': '#,##0.00', 'border': 1})
        currency_columns = {13, 14, 15, 16}

        for col_num, (_, header) in enumerate(self._HEADERS):
            worksheet.write(0, col_num, header, header_format)
            worksheet.set_column(col_num, col_num, 18)

        for row_num, prop in enumerate(properties, start=1):
            row_values = self._serialize_row(prop)
            for col_num, value in enumerate(row_values):
                cell_format = currency_format if col_num in currency_columns else data_format
                worksheet.write(row_num, col_num, value, cell_format)

        workbook.close()
        output.seek(0)
        return output, f'{report_name}.xlsx'

    def _get_properties_for_report(self, property_id=None):
        Property = request.env['real_estate_management.property']
        ids_param = request.httprequest.args.get('ids', '').strip()

        if ids_param:
            property_ids = [
                int(value)
                for value in ids_param.split(',')
                if value.strip().isdigit()
            ]
            if not property_ids:
                return Property.browse(), 'Property Report'
            properties = Property.search([('id', 'in', property_ids)], order='id desc')
            if len(properties) == 1:
                report_name = f'Property Report - {properties.name}'
            else:
                report_name = f'Property Report ({len(properties)} selected)'
            return properties, report_name

        if property_id:
            properties = Property.search([('id', '=', property_id)], order='id desc')
            report_name = 'Property Report'
            if properties:
                report_name = f'Property Report - {properties[0].name}'
            return properties, report_name

        properties = Property.search([], order='id desc')
        return properties, 'Property Report'

    @http.route(
        ['/property/excel/report', '/property/excel/report/<int:property_id>'],
        type='http',
        auth='user',
    )
    def download_property_excel_report(self, property_id=None, ids=None):
        # `ids` comes from a query string like:
        #   /property/excel/report?ids=1,2,3
        # Odoo's routing wrapper only passes query parameters that exist in the
        # python function signature, so we declare it to avoid warnings.
        # Actual parsing is done in `_get_properties_for_report()` using
        # request.httprequest.args, so `ids` is not strictly required here.
        properties, report_name = self._get_properties_for_report(property_id)
        if not properties:
            return request.not_found()

        output, file_name = self._build_workbook(properties, report_name)
        return request.make_response(
            output.getvalue(),
            headers=[
                (
                    'Content-Type',
                    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                ),
                ('Content-Disposition', content_disposition(file_name)),
            ],
        )
