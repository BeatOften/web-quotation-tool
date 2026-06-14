import pytest
from app import create_app, db as _db
from app.models import User, Product, UserProductPrice
from config import Config


class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    WTF_CSRF_ENABLED = False
    SECRET_KEY = 'test-secret-key'


@pytest.fixture
def app():
    app = create_app(TestConfig)
    with app.app_context():
        _db.create_all()
        _seed_test_data()
        yield app
        _db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def db(app):
    return _db


def _seed_test_data():
    admin = User(username='admin', role='admin', is_active=True)
    admin.set_password('admin123')
    _db.session.add(admin)

    user1 = User(username='user1', role='user', is_active=True)
    user1.set_password('user1pass')
    _db.session.add(user1)

    user2 = User(username='user2', role='user', is_active=True)
    user2.set_password('user2pass')
    _db.session.add(user2)

    _db.session.flush()

    products = [
        ('Product A', 'SKU-A', 10.00),
        ('Product B', 'SKU-B', 20.00),
        ('Product C', 'SKU-C', 30.00),
        ('Product D', 'SKU-D', 40.00),
    ]
    product_objs = {}
    for name, sku, _ in products:
        p = Product(name=name, sku=sku, is_active=True)
        _db.session.add(p)
        _db.session.flush()
        product_objs[name] = p

    _db.session.add(UserProductPrice(user_id=user1.id, product_id=product_objs['Product A'].id, price=10.00))
    _db.session.add(UserProductPrice(user_id=user1.id, product_id=product_objs['Product B'].id, price=20.00))
    _db.session.add(UserProductPrice(user_id=user2.id, product_id=product_objs['Product C'].id, price=30.00))
    _db.session.add(UserProductPrice(user_id=user2.id, product_id=product_objs['Product D'].id, price=40.00))

    _db.session.commit()


@pytest.fixture
def auth_headers(client):
    """Log in as a user and return dict with session cookie info."""
    return {}


@pytest.fixture
def login_user1(client):
    client.post('/auth/login', data={
        'username': 'user1',
        'password': 'user1pass',
    })
    return client


@pytest.fixture
def login_user2(client):
    client.post('/auth/login', data={
        'username': 'user2',
        'password': 'user2pass',
    })
    return client


@pytest.fixture
def login_admin(client):
    client.post('/auth/login', data={
        'username': 'admin',
        'password': 'admin123',
    })
    return client
