# 🏗️ Odoo 18 Enterprise Management Suite

<p align="center">
  <img src="https://img.shields.io/badge/Odoo-18-875A7B?style=for-the-badge&logo=odoo&logoColor=white"/>
  <img src="https://img.shields.io/badge/Python-3.x-3776AB?style=for-the-badge&logo=python&logoColor=white"/>
  <img src="https://img.shields.io/badge/PostgreSQL-316192?style=for-the-badge&logo=postgresql&logoColor=white"/>
  <img src="https://img.shields.io/badge/XML-Views-FF6600?style=for-the-badge"/>
  <img src="https://img.shields.io/badge/QWeb-Reports-00A09D?style=for-the-badge"/>
</p>

> A production-ready, multi-domain ERP suite built entirely on the **Odoo 18** framework.
> Covering three distinct business domains across **40 custom ORM models**, **100+ dynamic XML views**,
> and **17,500+ lines** of clean Python/XML code.

---

## 📦 Modules Overview

| Module | Models | Views | Special Features |
|--------|:------:|:-----:|-----------------|
| 🏥 Hospital Management | 14 | 35 | Patient lifecycle, Prescriptions, Pharmacy workflow |
| 📚 Library Management | 10 | 33 | 3 Cron Jobs, Auto-fines, Borrow/Return Wizards |
| 🏢 Real Estate Management | 16 | 33 | State Machine Wizards, Offers, Kanban boards |
| **Total** | **40** | **101** | 8 Security Groups · QWeb Reports · OWL Components |

---

## 🏥 Module 1: Hospital Management

**Business Flow:**
```
Patient Registration → Doctor Assignment → Appointment Scheduling
       → Prescription Issuance → Pharmacy Fulfillment → Discharge
```

**Key Features:**
- Full patient lifecycle management from admission to discharge
- Real-time prescription tracking visible to pharmacy staff
- Room and department management with capacity tracking
- Disease and medicine catalog with prescription line items
- QWeb PDF prescription reports
- Role-based access: Hospital User · Doctor · Hospital Manager

**Models:** Hospital · Patient · Doctor · Department · Appointment · Admission · Medicine · Disease · Prescription · PrescriptionLine · Room · (+ 3 supporting models)

---

## 📚 Module 2: Library Management

**Business Flow:**
```
Member Registration → Book Reservation → Borrowing (Wizard)
       → Overdue Detection (Cron) → Fine Generation → Return (Wizard)
```

**Key Features:**
- Complete book catalog with authors, categories, and publishers
- Member management with borrowing history
- Optimized Borrow Wizard and Return Wizard for librarians
- **3 Automated Scheduled Actions (Cron Jobs)** running nightly:
  - Detect overdue borrowed books
  - Calculate fine amount based on days overdue
  - Auto-generate fine records without human intervention
- Fine tracking and payment status management
- Pivot views for borrow statistics and reporting

**Models:** Book · Author · Category · Publisher · Member · Borrow · Reservation · Fine · BorrowWizard (transient) · ReturnWizard (transient)

---

## 🏢 Module 3: Real Estate Management

**Business Flow:**
```
Building Setup → Property Listing → Client/Owner Assignment
       → Offer Management → State Wizard → Sale/Rejection
```

**Key Features:**
- Building and property portfolio management
- Client and owner relationship tracking
- Offer management with comparison tools
- **State Machine Wizard** enforcing strict workflow transitions:
```
  New → Offer Received → Offer Accepted → Sold
                                        → Cancelled
```
- Property tagging and type classification
- Kanban board for visual pipeline management
- ORM constraints preventing invalid state transitions

**Models:** Building · Property · Client · Owner · Offer · Tag · PropertyType · StateWizard (transient) · (+ 8 supporting models)

---

## 🔧 Technical Architecture

```
custom_addons/
├── hospital_management/
│   ├── models/          # 14 ORM models
│   ├── views/           # 35 XML views (Form, Tree, Kanban, Pivot)
│   ├── security/        # ir.model.access.csv + ir.rule
│   ├── report/          # QWeb PDF templates
│   └── data/            # Sequences, cron jobs
│
├── library_management/
│   ├── models/          # 10 ORM models (incl. 2 Transient Wizards)
│   ├── views/           # 33 XML views + Wizard dialogs
│   ├── security/        # 3-group access matrix
│   └── data/            # 3 ir.cron Scheduled Actions
│
└── real_estate_management/
    ├── models/          # 16 ORM models (incl. State Wizard)
    ├── views/           # 33 XML views + Kanban
    ├── security/        # ir.rule row-level record rules
    └── wizard/          # State transition wizard
```

---

## 🔐 Security Architecture

| Security Group | Module | Permissions |
|----------------|--------|------------|
| Hospital User | Hospital | Read / Create appointments |
| Doctor | Hospital | Read/Write own patients & prescriptions |
| Hospital Manager | Hospital | Full CRUD + reports |
| Library User | Library | Read books, create borrowing requests |
| Librarian | Library | Full borrowing operations + wizards |
| Library Manager | Library | Full CRUD + fine management |
| Real Estate Agent | Real Estate | Manage own properties & offers |
| Real Estate Manager | Real Estate | Full CRUD + all properties |

---

## 🚀 Installation

1. Clone this repository into your Odoo custom addons directory:
```bash
   git clone https://github.com/MustafaGamal123/odoo18-enterprise-suite.git
```

2. Add the path to `odoo.conf`:
```ini
   addons_path = /path/to/odoo/addons,/path/to/odoo18-enterprise-suite
```

3. Restart the Odoo server:
```bash
   ./odoo-bin -c odoo.conf
```

4. In Odoo: Enable **Developer Mode** → Update Apps List

5. Search and install:
   - `hospital_management`
   - `library_management`
   - `real_estate_management`

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Framework | Odoo 18 |
| Language | Python 3.x |
| Database | PostgreSQL |
| ORM | Odoo ORM (Many2one, One2many, Many2many) |
| Views | XML (Form, Tree, Kanban, Pivot) |
| Reporting | QWeb PDF Templates |
| Frontend Components | OWL (Odoo Web Library) |
| Automation | ir.cron Scheduled Actions |
| Security | ir.model.access.csv + ir.rule |
| Version Control | Git |

---

## 👨‍💻 Author

**Mostafa Gamal Mohamed**
Odoo Full Stack Developer · Cairo, Egypt

[![LinkedIn](https://img.shields.io/badge/LinkedIn-0077B5?style=flat&logo=linkedin&logoColor=white)](https://linkedin.com/in/mostafa-gamal-783475410)
[![GitHub](https://img.shields.io/badge/GitHub-100000?style=flat&logo=github&logoColor=white)](https://github.com/MustafaGamal123)
