# 📚 Odoo 18 Library Management System

<div align="center">

![Odoo Version](https://img.shields.io/badge/Odoo-18.0-875A7B?style=for-the-badge&logo=odoo)
![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python)
![License](https://img.shields.io/badge/License-LGPL--3-blue?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Production--Ready-green?style=for-the-badge)

A complete, enterprise-grade **Library Management System** built on Odoo 18.

</div>

---

## 🌟 Project Overview

This module provides a full-featured library management solution for Odoo 18, covering every aspect of library operations — from catalogue management to member borrowing, automatic fine calculation, reservation queues, and PDF report generation.

The module is designed to **portfolio-quality** standards and demonstrates professional Odoo 18 development practices.

---

## ✨ Features

### 📖 Catalogue Management
- **Book Catalogue** with cover images, ISBN-13 validation (check-digit algorithm), and barcode support
- **Multi-Author & Multi-Category** books with M2M relationships
- **Hierarchical Categories** (parent/child) for multi-level classification
- **Author Profiles** with biographical info, photo, nationality
- **Publisher Management** with contact details
- **Book Availability** tracking with multiple physical copies
- **Book Rating** system (0–5 stars)

### 👥 Member Management
- **Member Registration** with auto-generated Member ID (sequence)
- **Membership Types**: Standard, Student, Premium, Staff
- **Membership Lifecycle**: Active → Suspended → Expired
- **Custom Borrow Limits** per member
- **Member Photo** & biographical data
- **Linked Contact** to `res.partner` for address reuse

### 📋 Circulation (Borrow & Return)
- **Borrow Workflow**: Draft → Borrowed → Returned / Overdue
- **Return Wizard** with fine preview before confirming
- **Maximum Borrow Limit** enforcement (Python constraint)
- **14-day default loan period** (configurable)
- **Book Availability Check** on borrow (onchange warning)
- **Member Status Validation** before borrow

### 🕐 Overdue & Fine System
- **Automatic Overdue Detection** via daily cron job
- **Fine Calculation**: EGP 5.00 per overdue day (computed field)
- **Auto Fine Creation** on late return
- **Payment Tracking**: Pending → Partial → Paid
- **Fine Waiver** by library managers
- **Fine Report** PDF

### 📌 Reservation Queue
- **Priority-based Queue** (Normal, High, Urgent)
- **7-day expiry** on reservations with cron auto-expiry
- **Automatic Notification** when reserved book becomes available
- **Fulfill-to-Borrow** conversion in one click

### 📧 Email Notifications
- ✉️ Borrow Confirmation (with due date reminder)
- ✉️ Return Confirmation (with fine notice if late)
- 🚨 Overdue Notice (sent daily by cron)
- 📗 Reservation Available Notification

### 📊 Views & Dashboard
- **Book**: Kanban (grouped by state), List, Form, Graph (pie), Pivot
- **Member**: List, Form (with smart buttons), Kanban
- **Borrow Records**: List, Form, **Calendar View**, Graph (bar)
- **Reservations**: List, Form
- **Fines**: List, Form

### 📄 PDF Reports
- **Borrow Receipt** — printed at checkout
- **Library Membership Card** — premium styled card with member photo
- **Fine Notice** — payment demand with detailed breakdown

### 🔒 Security
- **3 Tiers**: Library User → Librarian → Manager
- Graduated access: read-only, operational, full control

---

## 🏗️ Module Structure

```
library_management/
├── __init__.py                          # Root package init
├── __manifest__.py                      # Module manifest
│
├── models/
│   ├── __init__.py
│   ├── library_category.py             # Hierarchical categories (_parent_store)
│   ├── library_author.py               # Author with bio & book count
│   ├── library_publisher.py            # Publisher contact & book list
│   ├── library_book.py                 # Core book: ISBN-13, copies, state
│   ├── library_member.py               # Member with lifecycle & limits
│   ├── library_borrow.py               # Borrow workflow + auto fine
│   ├── library_reservation.py          # Priority queue reservations
│   └── library_fine.py                 # Fine tracking & payment
│
├── views/
│   ├── library_book_views.xml           # List, Form, Kanban, Search, Graph, Pivot
│   ├── library_author_views.xml         # List, Form, Kanban, Search
│   ├── library_category_views.xml       # List, Form, Search (hierarchy)
│   ├── library_publisher_views.xml      # List, Form, Search
│   ├── library_member_views.xml         # List, Form, Kanban, Search
│   ├── library_borrow_views.xml         # List, Form, Calendar, Graph, Search
│   ├── library_reservation_views.xml    # List, Form, Search
│   ├── library_fine_views.xml           # List, Form, Search
│   ├── library_dashboard_views.xml      # Dashboard quick actions
│   └── library_menu_views.xml           # Full menu hierarchy
│
├── wizard/
│   ├── __init__.py
│   ├── borrow_wizard.py                 # Quick borrow dialog
│   ├── borrow_wizard_views.xml
│   ├── return_wizard.py                 # Return with fine preview
│   └── return_wizard_views.xml
│
├── security/
│   ├── library_security.xml             # Groups: User, Librarian, Manager
│   └── ir.model.access.csv             # Access rights CSV
│
├── data/
│   ├── library_sequences.xml            # IR sequences (member ID, borrow ref, etc.)
│   ├── mail_templates.xml               # 4 HTML email templates
│   ├── library_cron.xml                 # 3 scheduled jobs
│   └── demo_data.xml                    # Sample data (books, members, borrows)
│
├── report/
│   ├── borrow_receipt_report.xml        # QWeb PDF: borrow receipt
│   ├── library_card_report.xml          # QWeb PDF: membership card
│   └── fine_report.xml                  # QWeb PDF: fine notice
│
└── static/
    └── description/
        └── icon.png                      # Module icon
```

---

## 🛠️ Technologies Used

| Technology | Version | Purpose |
|---|---|---|
| **Odoo** | 18.0 | Framework |
| **Python** | 3.11+ | Business logic |
| **PostgreSQL** | 16+ | Database |
| **QWeb** | Odoo 18 | PDF report templates |
| **XML** | - | Views, data, security |
| **OWL (Odoo Web Library)** | 2.x | Frontend framework (inherited) |

---

## ⚙️ Installation

### Prerequisites
- Odoo 18.0 installed and running
- Python 3.11+
- PostgreSQL 14+

### Steps

1. **Clone or download** this repository into your `custom_addons` directory:
   ```bash
   git clone https://github.com/yourusername/odoo18-library-management.git
   ```

2. **Add to `addons_path`** in `odoo.conf`:
   ```ini
   addons_path = /path/to/odoo/addons,/path/to/custom_addons
   ```

3. **Restart the Odoo server**:
   ```bash
   python odoo-bin -c odoo.conf
   ```

4. **Install via Odoo UI**:
   - Go to **Apps** → Search for `Library Management System`
   - Click **Install**

5. *(Optional)* **Load with demo data**:
   ```bash
   python odoo-bin -c odoo.conf -d mydb --init library_management --load-language en_US
   ```

---

## 🔧 Configuration

### Security Groups
After installation, assign users to the appropriate group:
- **Library → User** — read-only access to catalogue + own reservations
- **Library → Librarian** — manage books, members, borrows, returns, fines
- **Library → Manager** — full access including settings and reports

### Fine Rate
The default fine rate is **EGP 5.00 per overdue day**, defined in:
`models/library_borrow.py` → `FINE_RATE_PER_DAY = 5.0`

### Loan Period
Default loan period is **14 days**, defined in:
`models/library_borrow.py` → `DEFAULT_LOAN_DAYS = 14`

### Cron Jobs
Three scheduled actions run automatically:
| Job | Schedule | Action |
|---|---|---|
| Detect Overdue Borrows | Daily 02:00 | Marks borrowed records as overdue |
| Expire Memberships | Daily 01:00 | Updates expired member statuses |
| Expire Reservations | Daily 03:00 | Cancels expired reservations |

---

## 📸 Screenshots

> _Install the module and navigate to Library in the main menu to see the system in action._

| Feature | Description |
|---|---|
| **Book Kanban** | Colour-coded by availability status |
| **Book Form** | Smart buttons for borrows, reservations, copies |
| **Member Card** | Gradient library card PDF |
| **Borrow Calendar** | Visual borrow schedule |
| **Fine Report** | Professional fine notice PDF |

---

## 🔮 Future Improvements

- [ ] QR code generation for book barcodes
- [ ] Online catalogue portal (Odoo website integration)
- [ ] WhatsApp/SMS notifications
- [ ] Book reviews & ratings by members
- [ ] Multi-branch / multi-library support
- [ ] Barcode scanner integration (hardware)
- [ ] E-book / digital resource management
- [ ] Automated fine payment via online gateway
- [ ] Advanced analytics dashboard

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feat/amazing-feature`)
3. Commit your changes following conventional commits
4. Push to the branch and open a Pull Request

---

## 📝 License

This project is licensed under the **LGPL-3** License — see the [LICENSE](LICENSE) file for details.

---

## 👨‍💻 Author

Built as a **portfolio-quality** Odoo 18 module demonstrating:
- Professional ORM model design
- Clean XML view architecture  
- Business logic with validation
- Security group hierarchy
- QWeb PDF reports
- Scheduled actions & email templates

---

<div align="center">
Made with ❤️ for Odoo 18 Development
</div>
