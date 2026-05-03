# app.py - Flask backend for reimbursement processor

import base64
import os

from flask import Flask, jsonify, request, send_file, send_from_directory

from models import BillData, ExcelGenerationError, OCRExtractionError
import ocr_service
import excel_generator

app = Flask(__name__, static_folder='static', static_url_path='')

TEMPLATE_PATH = os.path.join(
    'template', 'YT Ref _ Aashna Claim Form _ Mumbai 25th-27th Oct.xlsx'
)


@app.route('/')
def index():
    return send_from_directory(app.static_folder, 'index.html')


@app.route('/process', methods=['POST'])
def process():
    files = request.files.getlist('files')
    categories = request.form.getlist('categories')

    if not files or not categories or len(files) != len(categories):
        return jsonify({'success': False, 'errors': [], 'file': None}), 400

    bills = []
    errors = []

    for uploaded_file, category in zip(files, categories):
        try:
            image_bytes = uploaded_file.read()
            bill = ocr_service.extract_bill_data(image_bytes, category, filename=uploaded_file.filename or '')
            bill.source_filename = uploaded_file.filename or ''
            bills.append(bill)
        except OCRExtractionError as e:
            errors.append({
                'filename': uploaded_file.filename or '',
                'category': category,
                'reason': str(e),
            })
        except Exception as e:
            errors.append({
                'filename': uploaded_file.filename or '',
                'category': category,
                'reason': f'Unexpected error: {e}',
            })

    # All bills failed
    if not bills:
        return jsonify({'success': False, 'errors': errors, 'file': None}), 200

    # Generate Excel from successful bills
    try:
        excel_bytes = excel_generator.generate_excel(bills, TEMPLATE_PATH)
    except ExcelGenerationError as e:
        return jsonify({'success': False, 'error': str(e)}), 500

    # All bills succeeded — return file directly
    if not errors:
        from io import BytesIO

        return send_file(
            BytesIO(excel_bytes),
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name='reimbursement.xlsx',
        )

    # Partial failure — return JSON with base64-encoded file + errors
    encoded_file = base64.b64encode(excel_bytes).decode('utf-8')
    return jsonify({
        'success': False,
        'errors': errors,
        'file': encoded_file,
    }), 200


if __name__ == '__main__':
    app.run(debug=True)
