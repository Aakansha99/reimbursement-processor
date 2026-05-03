# ocr_service.py - Bill data extraction from PDFs and images

import io
import json
import os
import re
import time

from models import BillData, OCRExtractionError

# Base fields required for every category
_BASE_FIELDS = ["amount", "description", "date"]

# Additional required fields per category
_CATEGORY_FIELDS = {
    "flight": ["origin", "destination"],
    "cabs": ["origin", "destination"],
    "hotel": ["hotel_name", "stay_dates"],
    "food": [],
}


def _extract_text_from_pdf(pdf_bytes: bytes, filename: str) -> str:
    """Extract all text from a PDF using pdfplumber."""
    import pdfplumber

    try:
        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            pages_text = []
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    pages_text.append(text)
            return "\n".join(pages_text)
    except Exception as e:
        raise OCRExtractionError(filename, "pdf_parse", f"Failed to read PDF: {e}")


def _extract_amount(text: str) -> float | None:
    """Extract the total/grand amount from bill text."""
    patterns = [
        r'(?:grand\s*total|total\s*amount|total\s*fare|total\s*charge|net\s*amount|amount\s*payable|total)\s*[:\-]?\s*(?:Rs\.?|INR|₹)?\s*([\d,]+\.?\d*)',
        r'(?:Rs\.?|INR|₹)\s*([\d,]+\.?\d*)',
        r'([\d,]+\.\d{2})',
    ]
    amounts = []
    for pattern in patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        for m in matches:
            try:
                val = float(m.replace(",", ""))
                if val > 0:
                    amounts.append(val)
            except ValueError:
                continue
        if amounts:
            break
    return max(amounts) if amounts else None


def _extract_date(text: str) -> str | None:
    """Extract a date from bill text."""
    patterns = [
        r'(\d{1,2}[-/]\w{3}[-/]\d{2,4})',
        r'(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})',
        r'(\w{3,9}\s+\d{1,2},?\s+\d{4})',
        r'(\d{1,2}\s+\w{3,9}\s+\d{4})',
        r'(\d{1,2}\s+\w{3}\s+\d{2,4})',
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1).strip()
    return None


def _add_spaces_to_camelcase(text: str) -> str:
    """Add spaces between camelCase/PascalCase words. e.g. 'HoteltoVenue' -> 'Hotel to Venue'."""
    # Insert space before uppercase letters that follow lowercase
    spaced = re.sub(r'([a-z])([A-Z])', r'\1 \2', text)
    # Insert space before uppercase letters that are followed by lowercase (for sequences like "TOVenue")
    spaced = re.sub(r'([A-Z]+)([A-Z][a-z])', r'\1 \2', spaced)
    return spaced


def _extract_route_from_filename(filename: str) -> tuple[str, str] | None:
    """Extract origin and destination from filename.

    Handles formats like:
    - "19th Bangalore home - airport.pdf" -> ("Bangalore Home", "Airport")
    - "20thHoteltoVenue.pdf" -> ("Hotel", "Venue")
    - "21stVenue1toVenue2.pdf" -> ("Venue 1", "Venue 2")
    - "22ndHoteltoAirport.pdf" -> ("Hotel", "Airport")
    """
    # Remove extension
    name = re.sub(r'\.\w+$', '', filename)

    # Remove leading date prefix like "19th", "20th", "21st", "22nd", "1st", etc.
    name = re.sub(r'^\d{1,2}(?:st|nd|rd|th)\s*', '', name, flags=re.IGNORECASE)

    # Try splitting on " - " first (e.g. "Bangalore home - airport")
    parts = re.split(r'\s*-\s*', name, maxsplit=1)
    if len(parts) == 2 and parts[0].strip() and parts[1].strip():
        return _add_spaces_to_camelcase(parts[0].strip()), _add_spaces_to_camelcase(parts[1].strip())

    # Split on "to" — handles "HoteltoVenue", "Venue1toVenue2", "Hotel to Venue"
    parts = re.split(r'(?<=[a-z0-9])[Tt]o(?=[A-Z])|\s+[Tt]o\s+', name, maxsplit=1)
    if len(parts) == 2 and parts[0].strip() and parts[1].strip():
        return _add_spaces_to_camelcase(parts[0].strip()), _add_spaces_to_camelcase(parts[1].strip())

    return None


def _extract_hotel_info(text: str) -> tuple[str | None, str | None]:
    """Extract hotel name and stay dates from hotel bill text."""
    hotel_name = None
    stay_dates = None

    name_match = re.search(r'(?:hotel|property)\s*[:\-]?\s*(.+?)(?:\n|$)', text, re.IGNORECASE)
    if name_match:
        hotel_name = name_match.group(1).strip()
    else:
        lines = [l.strip() for l in text.split("\n") if l.strip()]
        if lines:
            hotel_name = lines[0]

    checkin = re.search(r'(?:check[\s-]*in|arrival)\s*[:\-]?\s*(.+?)(?:\n|$)', text, re.IGNORECASE)
    checkout = re.search(r'(?:check[\s-]*out|departure)\s*[:\-]?\s*(.+?)(?:\n|$)', text, re.IGNORECASE)
    if checkin and checkout:
        stay_dates = f"{checkin.group(1).strip()} - {checkout.group(1).strip()}"
    else:
        range_match = re.search(r'(\d{1,2}\s*[-–]\s*\d{1,2}\s+\w{3,9}\s*\d{0,4})', text)
        if range_match:
            stay_dates = range_match.group(1).strip()

    return hotel_name, stay_dates


def _parse_pdf_bill(pdf_bytes: bytes, category: str, filename: str) -> BillData:
    """Parse a PDF bill using pdfplumber text extraction + regex."""
    text = _extract_text_from_pdf(pdf_bytes, filename)
    if not text.strip():
        raise OCRExtractionError(filename, "text", "PDF contains no extractable text")

    amount = _extract_amount(text)
    if amount is None:
        raise OCRExtractionError(filename, "amount")

    date = _extract_date(text)
    if date is None:
        raise OCRExtractionError(filename, "date")

    origin = None
    destination = None
    hotel_name = None
    stay_dates = None
    description = ""

    if category in ("flight", "cabs"):
        # Extract route from filename (more reliable for cab bills)
        route = _extract_route_from_filename(filename)
        if route:
            origin, destination = route
        else:
            raise OCRExtractionError(filename, "origin", "Could not extract route from filename")
        description = f"FROM {origin} TO {destination}"
    elif category == "hotel":
        hotel_name, stay_dates = _extract_hotel_info(text)
        if not hotel_name:
            raise OCRExtractionError(filename, "hotel_name")
        description = hotel_name
        if stay_dates:
            date = stay_dates
    elif category == "food":
        description = "food bill"

    return BillData(
        category=category, amount=amount, description=description,
        date=date, origin=origin, destination=destination,
        hotel_name=hotel_name, stay_dates=stay_dates,
        source_filename=filename,
    )


def _parse_image_with_gemini(image_bytes: bytes, category: str, filename: str) -> BillData:
    """Fall back to Gemini Vision API for image files."""
    import google.generativeai as genai

    api_key = os.environ.get("GEMINI_API_KEY", "")
    if not api_key:
        raise OCRExtractionError(filename, "api_key", "GEMINI_API_KEY not set (needed for image files)")

    genai.configure(api_key=api_key)

    prompt = (
        "Extract the following fields from this bill image and return ONLY valid JSON.\n"
        'Required: "amount" (number), "description" (string), "date" (string e.g. "25-Oct-2024")\n'
    )
    if category in ("flight", "cabs"):
        prompt += 'Also: "origin", "destination"\n'
    elif category == "hotel":
        prompt += 'Also: "hotel_name", "stay_dates"\n'

    mime_type = "image/png" if filename.lower().endswith(".png") else "image/jpeg"
    image_part = {"mime_type": mime_type, "data": image_bytes}
    model = genai.GenerativeModel("gemini-2.0-flash")

    max_retries = 3
    for attempt in range(max_retries):
        try:
            response = model.generate_content([prompt, image_part])
            text = response.text
            break
        except Exception as e:
            if "429" in str(e) and attempt < max_retries - 1:
                time.sleep(30 * (attempt + 1))
            else:
                raise

    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned[cleaned.index("\n") + 1:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip()

    try:
        data = json.loads(cleaned)
    except (json.JSONDecodeError, ValueError):
        raise OCRExtractionError(filename, "json", "LLM returned non-JSON response")

    required = _BASE_FIELDS + _CATEGORY_FIELDS.get(category, [])
    for field in required:
        if field not in data or not str(data.get(field, "")).strip():
            raise OCRExtractionError(filename, field)

    try:
        amt = float(data["amount"])
    except (ValueError, TypeError):
        raise OCRExtractionError(filename, "amount")

    return BillData(
        category=category, amount=amt, description=str(data["description"]),
        date=str(data["date"]), origin=data.get("origin"),
        destination=data.get("destination"), hotel_name=data.get("hotel_name"),
        stay_dates=data.get("stay_dates"), source_filename=filename,
    )


def extract_bill_data(file_bytes: bytes, category: str, filename: str = "") -> BillData:
    """Extract bill data from a PDF (using pdfplumber) or image (using Gemini)."""
    if filename.lower().endswith(".pdf"):
        return _parse_pdf_bill(file_bytes, category, filename)
    else:
        return _parse_image_with_gemini(file_bytes, category, filename)
