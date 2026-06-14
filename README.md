# Quotation System

A Python Flask web demo for user-specific product pricing, quote generation, and XLSX import/export.

## Features

- User login with role-based access (user / admin)
- Searchable product dropdown (Select2 with AJAX search)
- Quote table with editable qty, read-only price from DB
- XLSX export with formatted quotation, unique Order ID
- Admin: manage user product prices online
- Admin: bulk import prices via XLSX with detailed results

## Quick Start

```bash
# Create virtual environment
python -m venv .venv

# Activate (Linux/Mac)
source .venv/bin/activate

# Activate (Windows)
.venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Seed demo data
python scripts/seed_demo.py

# Run
flask --app app run --debug
```

Open http://localhost:5000

## Demo Accounts

| Username | Password    | Role  |
|----------|-------------|-------|
| admin    | admin123    | Admin |
| user1    | user1pass   | User  |
| user2    | user2pass   | User  |

## Demo Data

- 12 products in database
- user1 has prices for 8 products
- user2 has prices for 8 products (some overlap, some different)

## Running Tests

```bash
pytest -q
```

## XLSX Import Format

First sheet must have one of these headers:

**Option 1 (product_name + price):**

| product_name     | price |
|------------------|------:|
| Wireless Mouse   | 22.00 |
| Mechanical Keyboard | 85.00 |

**Option 2 (sku + product_name + price):**

| sku    | product_name       | price |
|--------|--------------------|------:|
| WM-001 | Wireless Mouse     | 22.00 |
| MK-002 | Mechanical Keyboard | 85.00 |

Matching is by SKU first, then product_name. Unknown products are rejected. No new products are created from imports.

## Project Structure

```
app/
  __init__.py      - Flask app factory
  models.py        - User, Product, UserProductPrice
  auth/            - Login/logout
  quote/           - Quote page, search API, XLSX export
  admin/           - Price management, user/product search, XLSX import
  templates/       - Jinja2 templates (Bootstrap 5 + Select2)
  static/          - CSS and JS
scripts/
  seed_demo.py     - Initialize demo data
tests/             - pytest test suite
```

## Security

- CSRF protection on all forms
- Password hashing with Werkzeug
- Prices always read from database, never from client
- Product/user validation against database
- Role-based access control with server-side enforcement
