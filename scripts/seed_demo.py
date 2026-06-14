#!/usr/bin/env python3
"""Seed the database with demo data."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app import create_app, db
from app.models import User, Product, UserProductPrice

app = create_app()

PRODUCTS = [
    ('Wireless Mouse', 'WM-001', 25.00),
    ('Mechanical Keyboard', 'MK-002', 89.99),
    ('USB-C Hub', 'UC-003', 45.50),
    ('27" Monitor', 'MN-004', 299.99),
    ('Webcam HD', 'WC-005', 79.99),
    ('Noise Cancelling Headphones', 'HP-006', 199.00),
    ('External SSD 1TB', 'SS-007', 129.99),
    ('Portable Charger 20000mAh', 'PC-008', 49.99),
    ('Bluetooth Speaker', 'BS-009', 59.99),
    ('Ergonomic Chair', 'EC-010', 450.00),
    ('Standing Desk', 'SD-011', 599.99),
    ('Laptop Stand', 'LS-012', 34.99),
]

USER1_PRICES = {
    'Wireless Mouse': 25.00,
    'Mechanical Keyboard': 89.99,
    'USB-C Hub': 45.50,
    '27" Monitor': 299.99,
    'Webcam HD': 79.99,
    'Noise Cancelling Headphones': 199.00,
    'External SSD 1TB': 129.99,
    'Portable Charger 20000mAh': 49.99,
}

USER2_PRICES = {
    'Mechanical Keyboard': 95.00,
    'USB-C Hub': 42.00,
    '27" Monitor': 310.00,
    'Bluetooth Speaker': 55.00,
    'Ergonomic Chair': 425.00,
    'Standing Desk': 580.00,
    'Laptop Stand': 30.00,
    'Portable Charger 20000mAh': 45.00,
}


def seed():
    with app.app_context():
        db.drop_all()
        db.create_all()

        admin = User(username='admin', role='admin', is_active=True)
        admin.set_password('admin123')
        db.session.add(admin)

        user1 = User(username='user1', role='user', is_active=True)
        user1.set_password('user1pass')
        db.session.add(user1)

        user2 = User(username='user2', role='user', is_active=True)
        user2.set_password('user2pass')
        db.session.add(user2)

        db.session.flush()

        product_map = {}
        for name, sku, _ in PRODUCTS:
            product = Product(name=name, sku=sku, is_active=True)
            db.session.add(product)
            db.session.flush()
            product_map[name] = product

        for name, price in USER1_PRICES.items():
            product = product_map[name]
            upp = UserProductPrice(
                user_id=user1.id,
                product_id=product.id,
                price=price,
            )
            db.session.add(upp)

        for name, price in USER2_PRICES.items():
            product = product_map[name]
            upp = UserProductPrice(
                user_id=user2.id,
                product_id=product.id,
                price=price,
            )
            db.session.add(upp)

        db.session.commit()
        print('Database seeded successfully!')
        print(f'  Admin: admin / admin123')
        print(f'  User1: user1 / user1pass')
        print(f'  User2: user2 / user2pass')
        print(f'  Products: {len(PRODUCTS)}')
        print(f'  User1 prices: {len(USER1_PRICES)}')
        print(f'  User2 prices: {len(USER2_PRICES)}')


if __name__ == '__main__':
    seed()
