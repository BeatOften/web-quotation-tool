"""Tests for XLSX import functionality."""
from io import BytesIO

from openpyxl import Workbook


def _make_xlsx(headers, rows):
    wb = Workbook()
    ws = wb.active
    ws.append(headers)
    for row in rows:
        ws.append(row)
    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf


class TestImport:
    def test_import_valid_file(self, login_admin):
        data = _make_xlsx(
            ['product_name', 'price'],
            [
                ('Product A', '12.00'),
                ('Product B', '25.00'),
            ],
        )
        resp = login_admin.post(
            '/admin/users/2/prices/import',
            data={'file': (data, 'test.xlsx')},
            content_type='multipart/form-data',
        )
        assert resp.status_code == 200
        result = resp.get_json()
        assert result['total'] == 2
        assert result['new'] + result['updated'] > 0
        assert result['failed'] == 0

    def test_import_with_sku(self, login_admin):
        data = _make_xlsx(
            ['sku', 'product_name', 'price'],
            [
                ('SKU-A', 'Product A', '15.00'),
            ],
        )
        resp = login_admin.post(
            '/admin/users/2/prices/import',
            data={'file': (data, 'test.xlsx')},
            content_type='multipart/form-data',
        )
        assert resp.status_code == 200
        result = resp.get_json()
        assert result['new'] + result['updated'] == 1

    def test_import_unknown_product_rejected(self, login_admin):
        data = _make_xlsx(
            ['product_name', 'price'],
            [
                ('Unknown Product', '10.00'),
            ],
        )
        resp = login_admin.post(
            '/admin/users/2/prices/import',
            data={'file': (data, 'test.xlsx')},
            content_type='multipart/form-data',
        )
        assert resp.status_code == 200
        result = resp.get_json()
        assert result['failed'] == 1

    def test_import_duplicate_product_rejected(self, login_admin):
        data = _make_xlsx(
            ['product_name', 'price'],
            [
                ('Product A', '10.00'),
                ('Product A', '20.00'),
            ],
        )
        resp = login_admin.post(
            '/admin/users/2/prices/import',
            data={'file': (data, 'test.xlsx')},
            content_type='multipart/form-data',
        )
        assert resp.status_code == 200
        result = resp.get_json()
        assert result['failed'] > 0

    def test_import_negative_price_rejected(self, login_admin):
        data = _make_xlsx(
            ['product_name', 'price'],
            [
                ('Product A', '-5.00'),
            ],
        )
        resp = login_admin.post(
            '/admin/users/2/prices/import',
            data={'file': (data, 'test.xlsx')},
            content_type='multipart/form-data',
        )
        assert resp.status_code == 200
        result = resp.get_json()
        assert result['skipped'] > 0

    def test_import_invalid_price_rejected(self, login_admin):
        data = _make_xlsx(
            ['product_name', 'price'],
            [
                ('Product A', 'not_a_price'),
            ],
        )
        resp = login_admin.post(
            '/admin/users/2/prices/import',
            data={'file': (data, 'test.xlsx')},
            content_type='multipart/form-data',
        )
        assert resp.status_code == 200
        result = resp.get_json()
        assert result['skipped'] > 0

    def test_import_bad_header_rejected(self, login_admin):
        data = _make_xlsx(
            ['wrong', 'header'],
            [
                ('Product A', '10.00'),
            ],
        )
        resp = login_admin.post(
            '/admin/users/2/prices/import',
            data={'file': (data, 'test.xlsx')},
            content_type='multipart/form-data',
        )
        assert resp.status_code == 200
        result = resp.get_json()
        assert 'errors' in result
        assert len(result['errors']) > 0

    def test_import_not_xlsx_rejected(self, login_admin):
        data = BytesIO(b'not an xlsx file')
        resp = login_admin.post(
            '/admin/users/2/prices/import',
            data={'file': (data, 'test.txt')},
            content_type='multipart/form-data',
        )
        assert resp.status_code == 400

    def test_import_empty_file_rejected(self, login_admin):
        data = _make_xlsx(['product_name', 'price'], [])
        resp = login_admin.post(
            '/admin/users/2/prices/import',
            data={'file': (data, 'empty.xlsx')},
            content_type='multipart/form-data',
        )
        assert resp.status_code == 200
        result = resp.get_json()
        assert len(result.get('errors', [])) > 0 or result['total'] == 0

    def test_import_transaction_rollback_on_error(self, login_admin):
        """If one row has a fatal error, no changes should persist."""
        data = _make_xlsx(
            ['product_name', 'price'],
            [
                ('Product A', '99.00'),
                ('Unknown XYZ', '50.00'),
            ],
        )
        resp = login_admin.post(
            '/admin/users/2/prices/import',
            data={'file': (data, 'test.xlsx')},
            content_type='multipart/form-data',
        )
        result = resp.get_json()
        assert result['failed'] > 0
        assert result['updated'] == 0

        import_prices = login_admin.get('/admin/api/users/2/prices').get_json()
        for p in import_prices:
            if p['product_name'] == 'Product A':
                assert p['price'] != '99.00'

    def test_import_requires_admin(self, login_user1):
        data = _make_xlsx(['product_name', 'price'], [('Product A', '10.00')])
        resp = login_user1.post(
            '/admin/users/2/prices/import',
            data={'file': (data, 'test.xlsx')},
            content_type='multipart/form-data',
        )
        assert resp.status_code == 403

    def test_import_results_show_detailed_info(self, login_admin):
        data = _make_xlsx(
            ['product_name', 'price'],
            [
                ('Product A', '12.00'),
            ],
        )
        resp = login_admin.post(
            '/admin/users/2/prices/import',
            data={'file': (data, 'test.xlsx')},
            content_type='multipart/form-data',
        )
        result = resp.get_json()
        assert 'filename' in result
        assert 'target_user' in result
        assert 'total' in result
        assert 'new' in result
        assert 'updated' in result
        assert 'skipped' in result
        assert 'failed' in result
        assert 'errors' in result
