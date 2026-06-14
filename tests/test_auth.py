"""Tests for authentication."""


class TestLogin:
    def test_login_success_user(self, client):
        resp = client.post('/auth/login', data={
            'username': 'user1',
            'password': 'user1pass',
        }, follow_redirects=True)
        assert resp.status_code == 200
        assert b'New Quotation' in resp.data or b'New Quote' in resp.data

    def test_login_success_admin(self, client):
        resp = client.post('/auth/login', data={
            'username': 'admin',
            'password': 'admin123',
        }, follow_redirects=True)
        assert resp.status_code == 200
        assert b'Manage Prices' in resp.data or b'Manage User Prices' in resp.data

    def test_login_wrong_password(self, client):
        resp = client.post('/auth/login', data={
            'username': 'user1',
            'password': 'wrongpass',
        }, follow_redirects=True)
        assert resp.status_code == 200
        assert b'Invalid username or password' in resp.data

    def test_login_nonexistent_user(self, client):
        resp = client.post('/auth/login', data={
            'username': 'nobody',
            'password': 'somepass',
        }, follow_redirects=True)
        assert resp.status_code == 200
        assert b'Invalid username or password' in resp.data


class TestAccess:
    def test_unauthenticated_redirects_to_login(self, client):
        resp = client.get('/', follow_redirects=False)
        assert resp.status_code == 302
        assert '/auth/login' in resp.location

    def test_unauthenticated_api_rejected(self, client):
        resp = client.get('/api/products/search?q=test')
        assert resp.status_code == 302

    def test_user_cannot_access_admin_page(self, login_user1):
        resp = login_user1.get('/admin/prices', follow_redirects=False)
        assert resp.status_code == 403

    def test_user_cannot_access_admin_api(self, login_user1):
        resp = login_user1.get('/admin/api/users/search?q=test')
        assert resp.status_code == 403

    def test_logout(self, client):
        client.post('/auth/login', data={
            'username': 'user1',
            'password': 'user1pass',
        })
        resp = client.get('/auth/logout', follow_redirects=True)
        assert resp.status_code == 200
        assert b'Sign In' in resp.data or b'Login' in resp.data
