from decimal import Decimal, InvalidOperation
from typing import List, Dict, Tuple

from openpyxl import load_workbook

from app import db
from app.models import User, Product, UserProductPrice


def parse_import_file(
    file_stream,
    filename: str,
) -> Tuple[List[Dict], List[str]]:
    errors = []
    rows = []

    if not filename.lower().endswith('.xlsx'):
        return [], ['File must be .xlsx format']

    try:
        wb = load_workbook(file_stream, read_only=True, data_only=True)
    except Exception as e:
        return [], [f'Cannot open file: {e}']

    ws = wb.active
    if ws is None:
        return [], ['Workbook is empty']

    all_rows = list(ws.iter_rows(values_only=True))
    if len(all_rows) < 2:
        return [], ['File has no data rows (header only or empty)']

    header = all_rows[0]
    if header[0] is None:
        return [], ['First cell of header is empty']

    header_lower = [str(h).strip().lower() if h else '' for h in header]

    if header_lower[0] == 'sku' and len(header_lower) >= 3:
        mode = 'sku_product_price'
    elif header_lower[0] == 'product_name':
        mode = 'product_price'
    else:
        return [], [
            'Invalid header format. Expected: "product_name | price" or "sku | product_name | price"',
        ]

    for row_idx, row in enumerate(all_rows[1:], start=2):
        if all(cell is None or (isinstance(cell, str) and cell.strip() == '') for cell in row):
            continue

        if mode == 'product_price':
            product_name = str(row[0]).strip() if row[0] else ''
            price_raw = row[1] if len(row) > 1 else None
            sku = None
        else:
            sku = str(row[0]).strip() if row[0] else ''
            product_name = str(row[1]).strip() if len(row) > 1 and row[1] else ''
            price_raw = row[2] if len(row) > 2 else None

        row_errors = []

        if not product_name and not sku:
            row_errors.append('Neither product name nor SKU provided')
        elif mode == 'product_price' and not product_name:
            row_errors.append('Product name is empty')

        price = None
        if price_raw is None or (isinstance(price_raw, str) and price_raw.strip() == ''):
            row_errors.append('Price is empty')
        else:
            try:
                price_val = Decimal(str(price_raw))
                if price_val < 0:
                    row_errors.append('Price cannot be negative')
                else:
                    price = price_val.quantize(Decimal('0.01'))
            except (InvalidOperation, ValueError):
                row_errors.append(f'Invalid price value: "{price_raw}"')

        rows.append({
            'row': row_idx,
            'product_name': product_name,
            'sku': sku,
            'price': price,
            'errors': row_errors,
        })

    return rows, errors


def process_import_rows(
    target_user: User,
    rows: List[Dict],
) -> Dict:
    result = {
        'total': len(rows),
        'new': 0,
        'updated': 0,
        'skipped': 0,
        'failed': 0,
        'errors': [],
    }

    seen_identifiers = {}
    duplicate_errors = []
    for row in rows:
        if row['errors']:
            continue
        identifier = row['sku'] or row['product_name']
        norm = identifier.lower().strip()
        if norm in seen_identifiers:
            dup_row = seen_identifiers[norm]
            duplicate_errors.append(
                f"Row {row['row']}: Duplicate product \"{identifier}\" (also appears in row {dup_row})",
            )
            row['errors'].append('Duplicate product')
        else:
            seen_identifiers[norm] = row['row']

    for err in duplicate_errors:
        result['errors'].append(err)

    to_commit = []
    has_fatal = False

    for row in rows:
        if row['errors']:
            if any('Duplicate' in e for e in row['errors']):
                result['failed'] += 1
            else:
                result['skipped'] += 1
            result['errors'].append(f"Row {row['row']}: {'; '.join(row['errors'])}")
            continue

        product = None
        if row['sku']:
            product = Product.query.filter_by(sku=row['sku'], is_active=True).first()

        if product is None and row['product_name']:
            product = Product.query.filter_by(name=row['product_name'], is_active=True).first()

        if product is None:
            identifier = row['sku'] or row['product_name']
            result['failed'] += 1
            result['errors'].append(
                f"Row {row['row']}: Product \"{identifier}\" not found in database",
            )
            has_fatal = True
            continue

        price_record = UserProductPrice.query.filter_by(
            user_id=target_user.id,
            product_id=product.id,
        ).first()

        if price_record:
            price_record.price = row['price']
            to_commit.append(price_record)
            result['updated'] += 1
        else:
            new_price = UserProductPrice(
                user_id=target_user.id,
                product_id=product.id,
                price=row['price'],
            )
            db.session.add(new_price)
            to_commit.append(new_price)
            result['new'] += 1

    if has_fatal:
        db.session.rollback()
        result['new'] = 0
        result['updated'] = 0
        return result

    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        result['errors'].append(f'Database error: {e}')
        result['failed'] += result['new'] + result['updated']
        result['new'] = 0
        result['updated'] = 0

    return result
