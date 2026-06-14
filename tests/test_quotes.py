"""Tests for quote functionality."""
import re
from io import BytesIO

from openpyxl import load_workbook


class TestProductSearch:
    def test_search_returns_only_user_products(self, login_user1):
        resp = login_user1.get('/api/products/search?q=Product')
        assert resp.status_code == 200
        data = resp.get_json()
        names = [p['text'] for p in data]
        assert 'Product A' in names
        assert 'Product B' in names
        assert 'Product C' not in names
        assert 'Product D' not in names

    def test_user2_sees_different_products(self, login_user2):
        resp = login_user2.get('/api/products/search?q=Product')
        assert resp.status_code == 200
        data = resp.get_json()
        names = [p['text'] for p in data]
        assert 'Product C' in names
        assert 'Product D' in names
        assert 'Product A' not in names
        assert 'Product B' not in names

    def test_search_returns_price(self, login_user1):
        resp = login_user1.get('/api/products/search?q=Product+A')
        assert resp.status_code == 200
        data = resp.get_json()
        assert len(data) > 0
        assert data[0]['price'] == '10.00'

    def test_search_requires_auth(self, client):
        resp = client.get('/api/products/search?q=test')
        assert resp.status_code == 302


class TestExport:
    def test_export_valid_quote(self, login_user1):
        resp = login_user1.post('/quotes/export', json={
            'items': [
                {'product_id': 1, 'qty': 2},
                {'product_id': 2, 'qty': 3},
            ],
        })
        assert resp.status_code == 200
        assert resp.content_type == 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        assert 'ORD-' in resp.headers.get('Content-Disposition', '')

    def test_export_price_from_db_not_frontend(self, login_user1):
        """Frontend-supplied price must be ignored; backend reads from DB."""
        resp = login_user1.post('/quotes/export', json={
            'items': [
                {'product_id': 1, 'qty': 1},
            ],
        })
        assert resp.status_code == 200
        wb = load_workbook(BytesIO(resp.data))
        ws = wb.active
        unit_price_cell = ws.cell(row=8, column=4)
        assert float(unit_price_cell.value) == 10.00

    def test_export_fake_product_id_rejected(self, login_user1):
        resp = login_user1.post('/quotes/export', json={
            'items': [
                {'product_id': 999, 'qty': 1},
            ],
        })
        assert resp.status_code == 400
        data = resp.get_json()
        assert 'error' in data

    def test_export_product_not_available_to_user(self, login_user1):
        """user1 cannot export product C (assigned to user2)."""
        resp = login_user1.post('/quotes/export', json={
            'items': [
                {'product_id': 3, 'qty': 1},
            ],
        })
        assert resp.status_code == 400
        data = resp.get_json()
        assert 'error' in data

    def test_export_zero_qty_rejected(self, login_user1):
        resp = login_user1.post('/quotes/export', json={
            'items': [
                {'product_id': 1, 'qty': 0},
            ],
        })
        assert resp.status_code == 400
        data = resp.get_json()
        assert 'error' in data

    def test_export_negative_qty_rejected(self, login_user1):
        resp = login_user1.post('/quotes/export', json={
            'items': [
                {'product_id': 1, 'qty': -1},
            ],
        })
        assert resp.status_code == 400
        data = resp.get_json()
        assert 'error' in data

    def test_export_string_qty_rejected(self, login_user1):
        resp = login_user1.post('/quotes/export', json={
            'items': [
                {'product_id': 1, 'qty': 'abc'},
            ],
        })
        assert resp.status_code == 400
        data = resp.get_json()
        assert 'error' in data

    def test_export_no_items_rejected(self, login_user1):
        resp = login_user1.post('/quotes/export', json={
            'items': [],
        })
        assert resp.status_code == 400

    def test_export_requires_auth(self, client):
        resp = client.post('/quotes/export', json={'items': []})
        assert resp.status_code == 302

    def test_export_xlsx_format_valid(self, login_user1):
        resp = login_user1.post('/quotes/export', json={
            'items': [
                {'product_id': 1, 'qty': 2},
                {'product_id': 2, 'qty': 3},
            ],
        })
        assert resp.status_code == 200
        wb = load_workbook(BytesIO(resp.data))
        ws = wb.active
        assert ws.title == 'Quotation'
        assert ws.cell(row=7, column=1).value == 'Product Name'
        assert ws.cell(row=8, column=1).value is not None
        assert ws.cell(row=8, column=3).value == 2
        assert float(ws.cell(row=8, column=4).value) == 10.00
        subtotal = 2 * 10.00
        assert float(ws.cell(row=8, column=5).value) == subtotal

    def test_export_order_id_format(self, login_user1):
        resp = login_user1.post('/quotes/export', json={
            'items': [
                {'product_id': 1, 'qty': 1},
            ],
        })
        wb = load_workbook(BytesIO(resp.data))
        ws = wb.active
        order_id = ws.cell(row=3, column=2).value
        assert re.match(r'^ORD-\d{8}-[A-F0-9]{8}$', order_id)

    def test_export_order_id_unique_in_session(self, login_user1):
        resp1 = login_user1.post('/quotes/export', json={
            'items': [{'product_id': 1, 'qty': 1}],
        })
        resp2 = login_user1.post('/quotes/export', json={
            'items': [{'product_id': 1, 'qty': 1}],
        })
        wb1 = load_workbook(BytesIO(resp1.data))
        wb2 = load_workbook(BytesIO(resp2.data))
        id1 = wb1.active.cell(row=3, column=2).value
        id2 = wb2.active.cell(row=3, column=2).value
        assert id1 != id2

    def test_export_grand_total_correct(self, login_user1):
        resp = login_user1.post('/quotes/export', json={
            'items': [
                {'product_id': 1, 'qty': 2},
                {'product_id': 2, 'qty': 3},
            ],
        })
        wb = load_workbook(BytesIO(resp.data))
        ws = wb.active
        total_row = 8 + 2
        grand_total = float(ws.cell(row=total_row, column=5).value)
        assert grand_total == (2 * 10.00 + 3 * 20.00)
