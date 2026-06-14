import secrets
from datetime import datetime, timezone
from decimal import Decimal
from typing import List, Tuple

from flask import current_app
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side, numbers
from openpyxl.utils import get_column_letter

from app import db
from app.models import User, Product, UserProductPrice


def generate_order_id() -> str:
    date_part = datetime.now(timezone.utc).strftime('%Y%m%d')
    random_part = secrets.token_hex(4).upper()
    return f'ORD-{date_part}-{random_part}'


def validate_quote_items(
    user: User,
    items: List[dict],
) -> Tuple[List[dict], List[str]]:
    validated = []
    errors = []

    for idx, item in enumerate(items):
        product_id = item.get('product_id')
        qty = item.get('qty')

        if not product_id:
            errors.append(f'Row {idx + 1}: missing product_id')
            continue

        try:
            product_id = int(product_id)
        except (ValueError, TypeError):
            errors.append(f'Row {idx + 1}: invalid product_id')
            continue

        try:
            qty_val = int(qty)
            if qty_val <= 0:
                errors.append(f'Row {idx + 1}: qty must be a positive integer')
                continue
        except (ValueError, TypeError):
            errors.append(f'Row {idx + 1}: qty must be a positive integer')
            continue

        price_record = UserProductPrice.query.filter_by(
            user_id=user.id,
            product_id=product_id,
        ).first()

        if price_record is None:
            errors.append(f'Row {idx + 1}: product not found or not available')
            continue

        product = db.session.get(Product, product_id)
        if product is None or not product.is_active:
            errors.append(f'Row {idx + 1}: product not found or not available')
            continue

        validated.append({
            'product_id': product.id,
            'product_name': product.name,
            'sku': product.sku,
            'qty': qty_val,
            'unit_price': price_record.price,
            'line_total': (price_record.price * Decimal(str(qty_val))).quantize(Decimal('0.01')),
        })

    return validated, errors


def generate_quote_xlsx(
    user: User,
    items: List[dict],
    order_id: str,
) -> Workbook:
    wb = Workbook()
    ws = wb.active
    ws.title = 'Quotation'

    header_font = Font(bold=True, size=11)
    header_fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
    header_font_white = Font(bold=True, size=11, color='FFFFFF')
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin'),
    )

    ws.merge_cells('A1:E1')
    title_cell = ws['A1']
    title_cell.value = 'Quotation'
    title_cell.font = Font(bold=True, size=16)
    title_cell.alignment = Alignment(horizontal='center')

    ws['A3'] = 'Order ID:'
    ws['A3'].font = header_font
    ws['B3'] = order_id
    ws['A4'] = 'Customer:'
    ws['A4'].font = header_font
    ws['B4'] = user.username
    ws['A5'] = 'Export Date:'
    ws['A5'].font = header_font
    ws['B5'] = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')

    headers = ['Product Name', 'SKU', 'Qty', 'Unit Price', 'Subtotal']
    for col_idx, header in enumerate(headers, 1):
        cell = ws.cell(row=7, column=col_idx)
        cell.value = header
        cell.font = header_font_white
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal='center')
        cell.border = thin_border

    grand_total = Decimal('0.00')
    for row_idx, item in enumerate(items, 8):
        ws.cell(row=row_idx, column=1, value=item['product_name']).border = thin_border
        ws.cell(row=row_idx, column=2, value=item['sku']).border = thin_border
        ws.cell(row=row_idx, column=3, value=item['qty']).border = thin_border
        ws.cell(row=row_idx, column=3).alignment = Alignment(horizontal='center')

        price_cell = ws.cell(row=row_idx, column=4)
        price_cell.value = float(item['unit_price'])
        price_cell.number_format = '#,##0.00'
        price_cell.border = thin_border
        price_cell.alignment = Alignment(horizontal='right')

        subtotal_cell = ws.cell(row=row_idx, column=5)
        subtotal_cell.value = float(item['line_total'])
        subtotal_cell.number_format = '#,##0.00'
        subtotal_cell.border = thin_border
        subtotal_cell.alignment = Alignment(horizontal='right')

        grand_total += item['line_total']

    total_row = 8 + len(items)
    ws.cell(row=total_row, column=4, value='Grand Total:').font = Font(bold=True, size=12)
    ws.cell(row=total_row, column=4).alignment = Alignment(horizontal='right')
    ws.cell(row=total_row, column=4).border = thin_border
    total_cell = ws.cell(row=total_row, column=5)
    total_cell.value = float(grand_total)
    total_cell.number_format = '#,##0.00'
    total_cell.font = Font(bold=True, size=12)
    total_cell.border = thin_border
    total_cell.alignment = Alignment(horizontal='right')

    ws.column_dimensions['A'].width = 30
    ws.column_dimensions['B'].width = 20
    ws.column_dimensions['C'].width = 10
    ws.column_dimensions['D'].width = 15
    ws.column_dimensions['E'].width = 15

    ws.freeze_panes = 'A8'

    return wb
