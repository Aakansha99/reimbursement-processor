# Design Document: Reimbursement Processor

## Overview

The Reimbursement Processor is a web application that automates travel expense reimbursement by allowing users to upload bill screenshots across four categories (Food, Hotel, Flight, Cabs), extracting billing details via OCR/image analysis, and populating a pre-defined Excel template with the extracted data. The filled Excel file is then downloadable.

The system follows a client-server architecture:
- A browser-based frontend provides category-organized upload sections and handles file selection, validation, and download.
- A backend server receives uploaded images, orchestrates OCR extraction, and generates the filled Excel output from a template.

### Key Design Decisions

1. **OCR via Multimodal LLM (e.g., Google Gemini Vision or OpenAI GPT-4o)**: Rather than traditional OCR libraries (Tesseract), we use a multimodal LLM API for bill analysis. This provides superior extraction accuracy for unstructured bill formats, handles varied layouts, and can extract semantic fields (origin/destination, hotel name, dates) without custom parsing rules.

2. **openpyxl for Excel manipulation**: Python's `openpyxl` library preserves formatting, styles, and structure of the existing `.xlsx` template while allowing cell-level writes.

3. **Flask backend**: Lightweight Python web framework suitable for the file upload + processing + download workflow.

4. **Vanilla HTML/CSS/JS frontend**: No framework needed — the UI is a single page with four upload sections and a submit/download button.

## Architecture

```mermaid
graph TD
    A[Browser Frontend] -->|POST /process multipart/form-data| B[Flask Backend]
    B --> C[OCR Service]
    C -->|Extracted fields| B
    B --> D[Excel Generator]
    D -->|Reads| E[Template .xlsx]
    D -->|Writes| F[Filled .xlsx]
    B -->|Returns file| A
```

### Request Flow

1. User uploads bill images organized by category on the frontend.
2. Frontend sends all images as a single multipart POST to `/process`, tagging each file with its category.
3. Backend iterates over each uploaded image, sends it to the OCR service, and collects extracted fields.
4. Backend passes all extracted bill data to the Excel Generator.
5. Excel Generator reads the template, writes one row per bill into the correct columns, and saves the output.
6. Backend returns the filled Excel file as a downloadable response.

## Components and Interfaces

### Frontend (`index.html` + `script.js` + `style.css`)

| Component | Responsibility |
|---|---|
| Category Sections | Four sections (Food, Hotel, Flight, Cabs) each with upload button and file list display |
| File Validator | Client-side check for allowed image types (PNG, JPG, JPEG) |
| Submit Button | Collects all files, sends multipart POST to backend |
| Status Display | Shows loading indicator, success message, or error details |
| Download Button | Appears after successful processing; triggers file download |

### Backend (`app.py`)

| Component | Responsibility |
|---|---|
| `/process` endpoint | Accepts multipart upload, orchestrates OCR + Excel generation, returns filled file |
| OCR Service (`ocr_service.py`) | Sends bill image to multimodal LLM API, parses structured response into bill data |
| Excel Generator (`excel_generator.py`) | Reads template, writes extracted data into correct cells, saves output |

### OCR Service Interface

```python
def extract_bill_data(image_bytes: bytes, category: str) -> BillData:
    """
    Sends image to multimodal LLM and extracts structured bill data.
    
    Args:
        image_bytes: Raw image file bytes
        category: One of "food", "hotel", "flight", "cabs"
    
    Returns:
        BillData with extracted fields
    
    Raises:
        OCRExtractionError: If required fields cannot be extracted
    """
```

### Excel Generator Interface

```python
def generate_excel(bills: list[BillData], template_path: str) -> bytes:
    """
    Reads the Excel template and populates it with bill data.
    
    Args:
        bills: List of extracted bill data objects
        template_path: Path to the .xlsx template file
    
    Returns:
        Bytes of the filled Excel file
    
    Raises:
        ExcelGenerationError: If template cannot be read or written
    """
```

## Data Models

```python
from dataclasses import dataclass
from typing import Optional

@dataclass
class BillData:
    category: str          # "food" | "hotel" | "flight" | "cabs"
    amount: float          # Total amount extracted from bill
    description: str       # Category-dependent description
    date: str              # Date string (e.g., "25-Oct-2024")
    origin: Optional[str] = None       # For flight/cabs only
    destination: Optional[str] = None  # For flight/cabs only
    hotel_name: Optional[str] = None   # For hotel only
    stay_dates: Optional[str] = None   # For hotel only (e.g., "25-27 Oct")
    source_filename: str = ""          # Original uploaded filename
```

### Column Mapping

| Category | Column C (Date) | Column D (Description) | Column J (Amount) | Column K (Amount) | Column L (Amount) |
|---|---|---|---|---|---|
| Flight | Travel date | "FROM {origin} TO {destination}" | ✓ amount | — | — |
| Cabs | Travel date | "FROM {origin} TO {destination}" | ✓ amount | — | — |
| Hotel | Stay dates | Hotel name | — | ✓ amount | — |
| Food | Bill date | "food bill {n}" (sequential) | — | — | ✓ amount |

### Row Assignment

Bills are written starting from a configurable start row (determined by inspecting the template). Each bill gets exactly one row. The order is: Flight bills, Cab bills, Hotel bills, Food bills (grouped by category for readability).


## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system — essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: One row per bill invariant

*For any* list of BillData objects passed to the Excel Generator, the number of written data rows in the output shall equal the number of bills, and each row shall have at most one amount column (J, K, or L) populated.

**Validates: Requirements 3.2**

### Property 2: Flight/Cab column mapping

*For any* BillData with category "flight" or "cabs", the Excel Generator shall write the amount to column J, a description containing the origin and destination (with "FROM" and "TO") to column D, and the travel date to column C of the assigned row.

**Validates: Requirements 3.3, 3.4, 3.5**

### Property 3: Hotel column mapping

*For any* BillData with category "hotel", the Excel Generator shall write the amount to column K, the hotel name to column D, and the stay dates to column C of the assigned row.

**Validates: Requirements 3.6, 3.7, 3.8**

### Property 4: Food column mapping with sequential labels

*For any* list of BillData objects with category "food", the Excel Generator shall write each bill's amount to column L, a sequentially numbered label ("food bill 1", "food bill 2", ...) to column D, and the bill date to column C of the assigned row, where the label number corresponds to the bill's position among food bills.

**Validates: Requirements 3.9, 3.10, 3.11**

### Property 5: Template preservation

*For any* list of bills processed by the Excel Generator, all cells in the output file that are outside the data rows shall be identical to the corresponding cells in the Template_File.

**Validates: Requirements 4.4**

### Property 6: File type validation

*For any* filename, the file type validator shall accept it if and only if its extension is one of PNG, JPG, or JPEG (case-insensitive). For rejected files, the error message shall mention the accepted formats.

**Validates: Requirements 5.1, 5.2**

### Property 7: OCR error identification

*For any* bill where the OCR engine fails to extract a required field, the returned error message shall contain both the bill's source filename and the name of the missing field.

**Validates: Requirements 2.7**

### Property 8: Failure reporting identifies failed bills

*For any* set of bills where processing fails, the error response shall include the filename and failure reason for each failed bill.

**Validates: Requirements 6.4**

## Error Handling

| Error Scenario | Component | Handling Strategy |
|---|---|---|
| Invalid file type uploaded | Frontend | Client-side validation rejects file, displays accepted formats (PNG, JPG, JPEG) |
| No files uploaded on submit | Frontend | Prevents submission, displays message requesting at least one bill |
| OCR fails to extract required field | Backend / OCR Service | Returns error with bill filename and missing field name; processing continues for other bills |
| OCR API unavailable / timeout | Backend / OCR Service | Returns 503 with descriptive error; suggests retry |
| Template file not found | Backend / Excel Generator | Returns 500 with message indicating template is missing |
| Excel write failure | Backend / Excel Generator | Returns 500 with descriptive error |
| Partial processing failure | Backend | Returns partial results: successfully processed bills generate the Excel, failed bills are reported with filenames and reasons |

### Error Response Format

```json
{
  "success": false,
  "errors": [
    {
      "filename": "hotel_receipt.jpg",
      "category": "hotel",
      "reason": "Could not extract hotel name from image"
    }
  ],
  "file": null
}
```

### Success Response

The `/process` endpoint returns the filled Excel file directly as a binary download (`application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`). If some bills fail but others succeed, the backend returns a JSON response with both the downloadable file (base64-encoded) and the error list, letting the frontend show warnings while still offering the partial download.

## Testing Strategy

### Unit Tests

Unit tests cover specific examples, edge cases, and error conditions:

- **Excel Generator**: Test with a known set of bills and verify exact cell values in the output.
- **File validation**: Test specific accepted and rejected file extensions.
- **OCR error formatting**: Test that error messages for specific missing fields contain the expected content.
- **Edge cases**: Empty bill list, single bill per category, all four categories populated, food bill sequential numbering with gaps in other categories.
- **Column mapping examples**: Verify a specific flight bill writes to J, a hotel bill to K, a food bill to L.

### Property-Based Tests

Property-based tests verify universal properties across randomly generated inputs. Use `hypothesis` (Python) as the property-based testing library.

Each property test must:
- Run a minimum of 100 iterations
- Reference the design document property with a tag comment
- Use `hypothesis.strategies` to generate random BillData instances

**Test tags follow this format:**
- `# Feature: reimbursement-processor, Property 1: One row per bill invariant`
- `# Feature: reimbursement-processor, Property 2: Flight/Cab column mapping`
- `# Feature: reimbursement-processor, Property 3: Hotel column mapping`
- `# Feature: reimbursement-processor, Property 4: Food column mapping with sequential labels`
- `# Feature: reimbursement-processor, Property 5: Template preservation`
- `# Feature: reimbursement-processor, Property 6: File type validation`
- `# Feature: reimbursement-processor, Property 7: OCR error identification`
- `# Feature: reimbursement-processor, Property 8: Failure reporting identifies failed bills`

### Test Structure

```
tests/
  test_excel_generator.py       # Unit + property tests for Excel generation (Properties 1-5)
  test_file_validation.py       # Unit + property tests for file type validation (Property 6)
  test_ocr_service.py           # Unit + property tests for OCR error handling (Property 7)
  test_app.py                   # Integration tests for the /process endpoint (Property 8)
```

### Key Generators (Hypothesis Strategies)

- **BillData generator**: Produces random BillData with valid category, random positive amount, random description strings, random date strings, and category-appropriate optional fields.
- **Bill list generator**: Produces lists of 1-20 random BillData objects with mixed categories.
- **Filename generator**: Produces random filenames with both valid (png, jpg, jpeg) and invalid extensions.
