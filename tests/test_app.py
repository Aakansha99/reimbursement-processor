# test_app.py - Integration tests for the /process endpoint

import base64
import io
import json
from unittest.mock import patch, MagicMock

import pytest

from app import app
from models import BillData, OCRExtractionError, ExcelGenerationError


@pytest.fixture
def client():
    app.config['TESTING'] = True
    with app.test_client() as c:
        yield c


def _make_file(name='receipt.png', content=b'fake-image'):
    return (io.BytesIO(content), name)


# --- Task 3.1: Static files and basic endpoint ---

def test_index_serves_html(client):
    resp = client.get('/')
    assert resp.status_code == 200


def test_process_rejects_empty_request(client):
    resp = client.post('/process')
    assert resp.status_code == 400


def test_process_rejects_mismatched_files_categories(client):
    data = {'files': [_make_file()]}
    # no categories
    resp = client.post('/process', data=data, content_type='multipart/form-data')
    assert resp.status_code == 400


# --- Task 3.2: OCR iteration and error collection ---

@patch('app.ocr_service.extract_bill_data')
def test_process_calls_ocr_per_file(mock_ocr, client):
    bill = BillData(category='food', amount=100.0, description='lunch', date='25-Oct-2024')
    mock_ocr.return_value = bill

    with patch('app.excel_generator.generate_excel', return_value=b'xlsxbytes'):
        data = {
            'files': [_make_file('a.png'), _make_file('b.jpg')],
            'categories': ['food', 'hotel'],
        }
        resp = client.post('/process', data=data, content_type='multipart/form-data')

    assert mock_ocr.call_count == 2
    assert resp.status_code == 200


# --- Task 3.3: All success returns file download ---

@patch('app.ocr_service.extract_bill_data')
@patch('app.excel_generator.generate_excel', return_value=b'xlsxbytes')
def test_all_success_returns_excel_file(mock_gen, mock_ocr, client):
    mock_ocr.return_value = BillData(
        category='food', amount=50.0, description='snack', date='1-Nov-2024'
    )

    data = {
        'files': [_make_file('food1.png')],
        'categories': ['food'],
    }
    resp = client.post('/process', data=data, content_type='multipart/form-data')

    assert resp.status_code == 200
    assert 'openxmlformats' in resp.content_type
    assert resp.data == b'xlsxbytes'


# --- Task 3.4: Partial failure returns JSON with base64 file + errors ---

@patch('app.ocr_service.extract_bill_data')
@patch('app.excel_generator.generate_excel', return_value=b'xlsxbytes')
def test_partial_failure_returns_json_with_file_and_errors(mock_gen, mock_ocr, client):
    def side_effect(image_bytes, category):
        if category == 'hotel':
            raise OCRExtractionError('hotel.jpg', 'hotel_name')
        return BillData(category='food', amount=75.0, description='dinner', date='2-Nov-2024')

    mock_ocr.side_effect = side_effect

    data = {
        'files': [_make_file('food1.png'), _make_file('hotel.jpg')],
        'categories': ['food', 'hotel'],
    }
    resp = client.post('/process', data=data, content_type='multipart/form-data')

    assert resp.status_code == 200
    body = resp.get_json()
    assert body['success'] is False
    assert len(body['errors']) == 1
    assert body['errors'][0]['filename'] == 'hotel.jpg'
    assert body['errors'][0]['category'] == 'hotel'
    assert body['file'] is not None
    # Verify base64 decodes to the excel bytes
    assert base64.b64decode(body['file']) == b'xlsxbytes'


# --- All fail returns JSON with null file ---

@patch('app.ocr_service.extract_bill_data')
def test_all_fail_returns_json_with_null_file(mock_ocr, client):
    mock_ocr.side_effect = OCRExtractionError('bad.png', 'amount')

    data = {
        'files': [_make_file('bad.png')],
        'categories': ['food'],
    }
    resp = client.post('/process', data=data, content_type='multipart/form-data')

    body = resp.get_json()
    assert body['success'] is False
    assert body['file'] is None
    assert len(body['errors']) == 1


# --- ExcelGenerationError returns 500 ---

@patch('app.ocr_service.extract_bill_data')
@patch('app.excel_generator.generate_excel', side_effect=ExcelGenerationError('template missing'))
def test_excel_generation_error_returns_500(mock_gen, mock_ocr, client):
    mock_ocr.return_value = BillData(
        category='food', amount=10.0, description='tea', date='3-Nov-2024'
    )

    data = {
        'files': [_make_file('food.png')],
        'categories': ['food'],
    }
    resp = client.post('/process', data=data, content_type='multipart/form-data')

    assert resp.status_code == 500
