# models.py - Data models and exception classes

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


class OCRExtractionError(Exception):
    """Raised when OCR fails to extract a required field from a bill image."""

    def __init__(self, filename: str, field_name: str, message: str = ""):
        self.filename = filename
        self.field_name = field_name
        if not message:
            message = f"Failed to extract '{field_name}' from '{filename}'"
        super().__init__(message)


class ExcelGenerationError(Exception):
    """Raised when Excel file generation fails."""
    pass
