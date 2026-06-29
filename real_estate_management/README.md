# Real Estate Management - Property Management Module

A comprehensive property management system for Odoo 18 with real estate management, offers, quotations, and invoicing.

## Features

### Core Features
- **Property Management**: Create, manage, and track properties with detailed information
  - Property types and tags for categorization
  - Multi-bedroom and area specifications
  - Garden and garage tracking
  - Owner and salesperson assignment

- **Owner Management**: Manage property owners with contact information
  - Phone numbers and addresses
  - Link to multiple properties
  - Email and activity tracking

- **Pricing & Offers**: 
  - Expected and selling price management
  - Automatic best offer calculation
  - Offer acceptance/refusal workflow
  - 90% minimum selling price validation

- **State Management**: 
  - Workflow states: Draft → Pending → Sold → Closed
  - Automatic state transitions
  - Status validation

- **Sales Integration**:
  - Create quotations directly from properties
  - Generate customer invoices
  - Track sales orders and invoices

- **Buildings**: Secondary module for managing building properties
  - Building types and tags
  - Building offers and tracking

- **Client Management**: Track interested buyers and contacts

### Advanced Features
- **OWL Client Action**: Custom property list view with search and filtering
- **REST API**: Full CRUD operations via HTTP endpoints
  - `/v1/properties` - List with filtering, sorting, pagination
  - `/v1/property/<id>` - Get, create, update, delete
  - `/v1/property/<id>/offers` - List offers for a property

- **Reports**: Excel property reports with sales information
- **Wizards**: Bulk state change wizard for multiple properties
- **Automation**: Cron jobs for checking selling dates

## Models

- `real_estate_management.property` - Main property model
- `real_estate_management.property.type` - Property type classification
- `real_estate_management.property.tag` - Property tags for organization
- `real_estate_management.property.offer` - Buyer offers
- `real_estate_management.property.line` - Bedroom specifications
- `real_estate_management.owner` - Property owner information
- `real_estate_management.client` - Interested buyer information
- `real_estate_management.building` - Building properties
- `real_estate_management.building.type` - Building type classification
- `real_estate_management.building.tag` - Building tags
- `real_estate_management.building.offer` - Building offers
- `real_estate_management.property.state.wizard` - Bulk state change wizard

## Security

Users must belong to the following groups to access features:
- `base.group_user` - Basic user access (read/write/create/delete all property-related records)

## Testing

Run tests with:
```bash
python odoo-bin -d <database> --test-enable --stop-after-init -i real_estate_management
```

Run specific tests:
```bash
python odoo-bin -d <database> --test-enable --stop-after-init \
    --test-tags /real_estate_management:PropertyModelTest
```

The module includes 25+ unit tests covering:
- Property creation and defaults
- Computed fields and constraints
- State transitions
- Offer acceptance and refusal
- Wizard functionality
- Price validation

## API Endpoints

### List Properties
```
GET /v1/properties
?q=keyword                    # Search by name/ref/description/postcode
&state=pending               # Filter by state
&property_type_id=1          # Filter by type
&min_expected_price=100000   # Range filters
&max_expected_price=500000
&order=expected_price desc   # Sorting
&limit=50                    # Pagination
&offset=0
```

### Get Property
```
GET /v1/property/<id>
```

### Create Property
```
POST /v1/property
{
  "name": "Beautiful Villa",
  "expected_price": 250000,
  "bedrooms": 4,
  "living_area": 150,
  "postcode": "12345"
}
```

### Update Property
```
PUT /v1/property/<id>
PATCH /v1/property/<id>
```

### Delete Property
```
DELETE /v1/property/<id>
```

### List Property Offers
```
GET /v1/property/<id>/offers
```

## Installation

1. Copy this module to your Odoo custom_addons directory
2. Install requisite modules: base, mail, account, sale_management, contacts
3. Install the module via the Odoo interface or CLI:
```bash
python odoo-bin -d <database> -i real_estate_management --stop-after-init
```

## Version

**18.0.0.1.3** - Compatible with Odoo 18

## Author

Mostafa Gamal

## License

LGPL-3
