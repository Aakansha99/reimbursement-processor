# Tasks: Reimbursement Processor

## Task 1: Project Setup and Data Models

- [x] 1.1 Initialize project structure with `app.py`, `ocr_service.py`, `excel_generator.py`, `static/` folder (index.html, script.js, style.css), and `tests/` folder
- [x] 1.2 Create `requirements.txt` with dependencies: Flask, openpyxl, hypothesis, pytest, requests (or openai/google-generativeai depending on LLM choice)
- [x] 1.3 Define `BillData` dataclass and `OCRExtractionError` / `ExcelGenerationError` exception classes in a `models.py` file

## Task 2: Frontend - Category Upload Interface

- [x] 2.1 Create `index.html` with four category sections (Food, Hotel, Flight, Cabs), each containing a heading, upload button (accept=".png,.jpg,.jpeg" multiple), and file list area
- [x] 2.2 Create `script.js` with file selection handling: on file input change, append selected files to a per-category list and display filenames under the category
- [x] 2.3 Add client-side file type validation: reject non-image files and display error message with accepted formats
- [x] 2.4 Add submit button that collects all files across categories, validates at least one file exists, and sends multipart POST to `/process` with category tags
- [x] 2.5 Add processing status UI: loading indicator on submit, disable submit button during processing, show success message or error details on completion
- [x] 2.6 Add download button that appears after successful processing and triggers browser download of the returned Excel file
- [x] 2.7 Create `style.css` with layout styling for category sections, upload areas, status messages, and buttons

## Task 3: Backend - Flask App and /process Endpoint

- [x] 3.1 Create `app.py` with Flask app serving static files and a `POST /process` endpoint that accepts multipart file uploads with category metadata
- [x] 3.2 In the `/process` endpoint, iterate over uploaded files, call OCR service for each, collect results and errors
- [x] 3.3 After OCR processing, pass successful BillData list to Excel Generator, return filled file as downloadable response
- [x] 3.4 Handle partial failures: if some bills fail OCR but others succeed, return JSON with base64-encoded Excel file and error list

## Task 4: OCR Service

- [x] 4.1 Create `ocr_service.py` with `extract_bill_data(image_bytes, category)` function that sends image to a multimodal LLM API
- [x] 4.2 Implement prompt engineering for each category: extract amount, description, date, and category-specific fields (origin/destination for flight/cabs, hotel name/stay dates for hotel)
- [x] 4.3 Parse LLM response into BillData object, raising OCRExtractionError with bill filename and missing field name on failure

## Task 5: Excel Generator

- [x] 5.1 Create `excel_generator.py` with `generate_excel(bills, template_path)` function that loads the template with openpyxl
- [x] 5.2 Implement row assignment: determine start row from template, assign one row per bill
- [x] 5.3 Implement column mapping: write Flight/Cab amounts to column J, Hotel to K, Food to L; descriptions to D; dates to C
- [x] 5.4 Implement food bill sequential labeling: "food bill 1", "food bill 2", etc. in column D
- [x] 5.5 Implement flight/cab description formatting: "FROM {origin} TO {destination}" in column D
- [x] 5.6 Save filled workbook to bytes buffer and return

