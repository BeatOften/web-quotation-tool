from decimal import Decimal
from io import BytesIO

from flask import Blueprint, render_template, request, jsonify, send_file
from flask_login import login_required, current_user
from sqlalchemy import or_

from app import db
from app.models import Product, UserProductPrice
from app.quote.services import generate_order_id, validate_quote_items, generate_quote_xlsx

quote_bp = Blueprint('quote', __name__, template_folder='../templates')


@quote_bp.route('/')
@login_required
def quote_page():
    return render_template('quote.html')


@quote_bp.route('/api/products/search')
@login_required
def search_products():
    q = request.args.get('q', '').strip()

    if len(q) > 100:
        return jsonify([])

    products = (
        Product.query.join(
            UserProductPrice,
            UserProductPrice.product_id == Product.id,
        )
        .filter(
            UserProductPrice.user_id == current_user.id,
            Product.is_active == True,
        )
        .filter(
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
            user_id=current_user.id,
            product_id=product.id,
        ).first()
        results.append({
            'id': product.id,
            'text': product.name,
            'sku': product.sku,
            'price': str(price_record.price) if price_record else '0.00',
        })

    return jsonify(results)


@quote_bp.route('/api/products/<int:product_id>/price')
@login_required
def get_product_price(product_id):
    price_record = UserProductPrice.query.filter_by(
        user_id=current_user.id,
        product_id=product_id,
    ).first()

    if price_record is None:
        return jsonify({'error': 'Product not available'}), 404

    product = db.session.get(Product, product_id)
    return jsonify({
        'price': str(price_record.price),
        'product_name': product.name if product else '',
        'sku': product.sku if product else '',
    })


@quote_bp.route('/quotes/export', methods=['POST'])
@login_required
def export_quote():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({'error': 'Invalid request'}), 400

    items = data.get('items', [])
    if not items:
        return jsonify({'error': 'No items provided'}), 400

    validated, errors = validate_quote_items(current_user, items)
    if errors:
        return jsonify({'error': '; '.join(errors)}), 400

    order_id = generate_order_id()
    wb = generate_quote_xlsx(current_user, validated, order_id)

    output = BytesIO()
    wb.save(output)
    output.seek(0)

    filename = f'quotation_{order_id}.xlsx'
    return send_file(
        output,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=filename,
    )
