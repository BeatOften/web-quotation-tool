"""Tests for admin functionality."""


class TestAdminAccess:
    def test_admin_can_access_prices_page(self, login_admin):
        resp = login_admin.get('/admin/prices')
        assert resp.status_code == 200

    def test_user_cannot_access_admin(self, login_user1):
        resp = login_user1.get('/admin/prices')
        assert resp.status_code == 403

    def test_unauthenticated_cannot_access_admin(self, client):
        resp = client.get('/admin/prices')
        assert resp.status_code == 302


class TestUserSearch:
    def test_admin_can_search_users(self, login_admin):
        resp = login_admin.get('/admin/api/users/search?q=user')
        assert resp.status_code == 200
        data = resp.get_json()
        usernames = [u['text'] for u in data]
        assert 'user1' in usernames
        assert 'user2' in usernames

    def test_admin_search_does_not_include_admin(self, login_admin):
        resp = login_admin.get('/admin/api/users/search?q=admin')
        assert resp.status_code == 200
        data = resp.get_json()
        usernames = [u['text'] for u in data]
        assert 'admin' not in usernames

    def test_user_cannot_search_users(self, login_user1):
        resp = login_user1.get('/admin/api/users/search?q=test')
        assert resp.status_code == 403


class TestPriceManagement:
    def test_admin_can_get_user_prices(self, login_admin):
        resp = login_admin.get('/admin/api/users/2/prices')
        assert resp.status_code == 200
        data = resp.get_json()
        assert isinstance(data, list)

    def test_admin_can_save_price(self, login_admin):
        resp = login_admin.post('/admin/api/users/2/prices/save', json={
            'items': [
                {'product_id': 1, 'price': '15.00'},
            ],
        })
        assert resp.status_code == 200
        data = resp.get_json()
        assert data['success'] >= 1

    def test_admin_save_invalid_product(self, login_admin):
        resp = login_admin.post('/admin/api/users/2/prices/save', json={
            'items': [
                {'product_id': 999, 'price': '15.00'},
            ],
        })
        assert resp.status_code == 200
        data = resp.get_json()
        assert len(data['errors']) > 0

    def test_admin_save_negative_price(self, login_admin):
        resp = login_admin.post('/admin/api/users/2/prices/save', json={
            'items': [
                {'product_id': 1, 'price': '-1.00'},
            ],
        })
        assert resp.status_code == 200
        data = resp.get_json()
        assert len(data['errors']) > 0

    def test_admin_save_invalid_price(self, login_admin):
        resp = login_admin.post('/admin/api/users/2/prices/save', json={
            'items': [
                {'product_id': 1, 'price': 'abc'},
            ],
        })
        assert resp.status_code == 200
        data = resp.get_json()
        assert len(data['errors']) > 0

    def test_admin_get_nonexistent_user_prices(self, login_admin):
        resp = login_admin.get('/admin/api/users/999/prices')
        assert resp.status_code == 404

    def test_user_cannot_save_prices(self, login_user1):
        resp = login_user1.post('/admin/api/users/2/prices/save', json={
            'items': [{'product_id': 1, 'price': '10.00'}],
        })
        assert resp.status_code == 403


class TestImportAccess:
    def test_user_cannot_import(self, login_user1):
        resp = login_user1.post('/admin/users/2/prices/import', data={})
        assert resp.status_code == 403
