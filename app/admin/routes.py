from decimal import Decimal, InvalidOperation
from functools import wraps
from io import BytesIO

from flask import Blueprint, render_template, request, jsonify, current_app
from flask_login import login_required, current_user
from sqlalchemy import or_

from app import db
from app.models import User, Product, UserProductPrice
from app.admin.services import parse_import_file, process_import_rows

admin_bp = Blueprint('admin', __name__, template_folder='../templates')


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_admin():
            return jsonify({'error': 'Admin access required'}), 403
        return f(*args, **kwargs)
    return decorated_function


@admin_bp.route('/prices')
@login_required
@admin_required
def prices_page():
    return render_template('admin_prices.html')


@admin_bp.route('/api/users/search')
@login_required
@admin_required
def search_users():
    q = request.args.get('q', '').strip()

    if len(q) > 100:
        return jsonify([])

    users = User.query.filter(
        User.role == 'user',
        User.is_active == True,
        User.username.ilike(f'%{q}%'),
    ).limit(20).all()

    return jsonify([
        {'id': u.id, 'text': u.username}
        for u in users
    ])


@admin_bp.route('/api/users/<int:user_id>/products/search')
@login_required
@admin_required
def search_user_products(user_id):
    target_user = db.session.get(User, user_id)
    if target_user is None:
        return jsonify({'error': 'User not found'}), 404

    q = request.args.get('q', '').strip()

    if len(q) > 100:
        return jsonify([])

    products = (
        Product.query.filter(
            Product.is_active == True,
            or_(
                Product.name.ilike(f'%{q}%'),
                Product.sku.ilike(f'%{q}%'),
            ),
        )
        .limit(20)
        .all()
    )

    results = []
    for product in products:
        price_record = UserProductPrice.query.filter_by(
            user_id=user_id,
            product_id=product.id,
        ).first()
        results.append({
            'id': product.id,
            'text': f"{product.name} ({product.sku})",
            'sku': product.sku,
            'price': str(price_record.price) if price_record else '',
        })

    return jsonify(results)


@admin_bp.route('/api/users/<int:user_id>/prices')
@login_required
@admin_required
def get_user_prices(user_id):
    target_user = db.session.get(User, user_id)
    if target_user is None:
        return jsonify({'error': 'User not found'}), 404

    prices = (
        UserProductPrice.query
        .filter_by(user_id=user_id)
        .join(Product)
        .filter(Product.is_active == True)
        .order_by(Product.name)
        .all()
    )

    return jsonify([
        {
            'id': p.id,
            'product_id': p.product_id,
            'product_name': p.product.name,
            'sku': p.product.sku,
            'price': str(p.price),
        }
        for p in prices
    ])


@admin_bp.route('/api/users/<int:user_id>/prices/save', methods=['POST'])
@login_required
@admin_required
def save_user_prices(user_id):
    target_user = db.session.get(User, user_id)
    if target_user is None:
        return jsonify({'error': 'User not found'}), 404

    data = request.get_json(silent=True)
    if not data:
        return jsonify({'error': 'Invalid request'}), 400

    items = data.get('items', [])
    errors = []
    success_count = 0

    for item in items:
        product_id = item.get('product_id')
        product_name = item.get('product_name', '').strip()
        price_raw = item.get('price')

        if product_id:
            try:
                product_id = int(product_id)
            except (ValueError, TypeError):
                errors.append(f'Invalid product_id: {product_id}')
                continue

            product = db.session.get(Product, product_id)
            if product is None or not product.is_active:
                errors.append(f'Product {product_id} not found or inactive')
                continue
        elif product_name:
            product = Product.query.filter_by(name=product_name).first()
            if product is None:
                product = Product(
                    name=product_name,
                    sku=item.get('sku', '').strip() or None,
                    is_active=True,
                )
                db.session.add(product)
                db.session.flush()
            product_id = product.id
            product_name = product.name
        else:
            errors.append('Missing product_id or product_name')
            continue

        prod_label = product_name or str(product_id)

        try:
            price_val = Decimal(str(price_raw))
            if price_val < 0:
                errors.append(f'Product {prod_label}: price cannot be negative')
                continue
            price_val = price_val.quantize(Decimal('0.01'))
        except (InvalidOperation, ValueError):
            errors.append(f'Product {prod_label}: invalid price value')
            continue

        price_record = UserProductPrice.query.filter_by(
            user_id=user_id,
            product_id=product_id,
        ).first()

        if price_record:
            price_record.price = price_val
        else:
            new_price = UserProductPrice(
                user_id=user_id,
                product_id=product_id,
                price=price_val,
            )
            db.session.add(new_price)

        success_count += 1

    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Database error: {e}'}), 500

    return jsonify({
        'success': success_count,
        'errors': errors,
    })


@admin_bp.route('/api/users/<int:user_id>/prices/delete', methods=['POST'])
@login_required
@admin_required
def delete_user_price(user_id):
    target_user = db.session.get(User, user_id)
    if target_user is None:
        return jsonify({'error': 'User not found'}), 404

    data = request.get_json(silent=True)
    if not data:
        return jsonify({'error': 'Invalid request'}), 400

    price_id = data.get('price_id')
    if not price_id:
        return jsonify({'error': 'Missing price_id'}), 400

    price_record = UserProductPrice.query.filter_by(
        id=price_id,
        user_id=user_id,
    ).first()

    if price_record is None:
        return jsonify({'error': 'Price record not found'}), 404

    db.session.delete(price_record)
    db.session.commit()

    return jsonify({'success': True})


@admin_bp.route('/users/<int:user_id>/prices/import', methods=['POST'])
@login_required
@admin_required
def import_prices(user_id):
    target_user = db.session.get(User, user_id)
    if target_user is None:
        return jsonify({'error': 'User not found'}), 404

    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400

    if not file.filename.lower().endswith('.xlsx'):
        return jsonify({'error': 'File must be .xlsx format'}), 400

    rows, parse_errors = parse_import_file(file.stream, file.filename)
    if parse_errors:
        return jsonify({
            'filename': file.filename,
            'target_user': target_user.username,
            'total': 0,
            'new': 0,
            'updated': 0,
            'skipped': 0,
            'failed': 0,
            'errors': parse_errors,
        })

    result = process_import_rows(target_user, rows)

    result['filename'] = file.filename
    result['target_user'] = target_user.username

    return jsonify(result)
