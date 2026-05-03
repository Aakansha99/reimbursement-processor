# excel_generator.py - Excel template population with extracted bill data

from io import BytesIO

import openpyxl

from models import BillData, ExcelGenerationError

# Row where data entry begins in the template (row 11 is headers, 12 is first data row)
START_ROW = 12

# Category ordering for grouped output
CATEGORY_ORDER = ["flight", "cabs", "hotel", "food"]


def generate_excel(bills: list[BillData], template_path: str) -> bytes:
    """Read the Excel template and populate it with bill data.

    Args:
        bills: List of extracted bill data objects
        template_path: Path to the .xlsx template file

    Returns:
        Bytes of the filled Excel file

    Raises:
        ExcelGenerationError: If template cannot be read or written
    """
    try:
        wb = openpyxl.load_workbook(template_path)
    except Exception as e:
        raise ExcelGenerationError(f"Failed to load template: {e}")

    try:
        ws = wb.active

        # Sort bills by category order for grouped readability
        sorted_bills = sorted(
            bills,
            key=lambda b: CATEGORY_ORDER.index(b.category.lower())
            if b.category.lower() in CATEGORY_ORDER
            else len(CATEGORY_ORDER),
        )

        food_counter = 0
        current_row = START_ROW

        for bill in sorted_bills:
            cat = bill.category.lower()

            # Column C: date
            if cat in ("flight", "cabs"):
                ws[f"C{current_row}"] = bill.date
            elif cat == "hotel":
                ws[f"C{current_row}"] = bill.stay_dates or bill.date
            elif cat == "food":
                ws[f"C{current_row}"] = bill.date

            # Column D: description
            if cat in ("flight", "cabs"):
                origin = bill.origin or ""
                destination = bill.destination or ""
                ws[f"D{current_row}"] = f"FROM {origin} TO {destination}"
            elif cat == "hotel":
                ws[f"D{current_row}"] = bill.hotel_name or bill.description
            elif cat == "food":
                food_counter += 1
                ws[f"D{current_row}"] = f"food bill {food_counter}"

            # Amount columns: J for flight/cabs, K for hotel, L for food
            if cat in ("flight", "cabs"):
                ws[f"J{current_row}"] = bill.amount
            elif cat == "hotel":
                ws[f"K{current_row}"] = bill.amount
            elif cat == "food":
                ws[f"L{current_row}"] = bill.amount

            current_row += 1

        # Save to bytes buffer
        buffer = BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        return buffer.read()

    except ExcelGenerationError:
        raise
    except Exception as e:
        raise ExcelGenerationError(f"Failed to generate Excel: {e}")
