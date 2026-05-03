# Requirements Document

## Introduction

A web application for processing travel expense reimbursements. Users upload bill screenshots across four expense categories (Food, Hotel, Flight, Cabs), the system extracts billing details via OCR/image analysis, and populates a pre-defined Excel template with the extracted data. Each bill occupies one row in the Excel output, with amounts placed in category-specific columns. The filled Excel file is then downloadable.

## Glossary

- **Web_App**: The reimbursement processor web application consisting of a frontend and backend
- **Frontend**: The browser-based user interface with four category sections and file upload controls
- **Backend**: The server-side component that receives uploaded images, performs OCR, and generates the filled Excel file
- **OCR_Engine**: The image analysis component that extracts text, amounts, dates, and descriptions from bill screenshots
- **Excel_Generator**: The component that reads the Excel template and populates it with extracted bill data
- **Template_File**: The pre-existing Excel file located at `template/YT Ref _ Aashna Claim Form _ Mumbai 25th-27th Oct.xlsx` used as the base for output
- **Bill_Screenshot**: A screenshot image of a bill uploaded by the user
- **Category**: One of four expense types: Food, Hotel, Flight, or Cabs
- **Row**: A single row in the Excel output; each bill maps to exactly one row

## Requirements

### Requirement 1: Category-Based Upload Interface

**User Story:** As a user, I want to see four distinct category sections on the webpage, so that I can upload bill screenshots organized by expense type.

#### Acceptance Criteria

1. THE Frontend SHALL display four category sections with headings: "Food", "Hotel", "Flight", and "Cabs"
2. WHEN a category section is displayed, THE Frontend SHALL include an upload button within that section
3. WHEN a user clicks an upload button, THE Frontend SHALL allow the user to select one or more image files (PNG, JPG, JPEG)
4. WHEN files are uploaded to a category, THE Frontend SHALL display a list of uploaded file names under that category
5. THE Frontend SHALL allow multiple separate uploads within each category section

### Requirement 2: Bill Screenshot Processing via OCR

**User Story:** As a user, I want the system to automatically extract billing details from my uploaded screenshots, so that I don't have to manually enter expense data.

#### Acceptance Criteria

1. WHEN a Bill_Screenshot is submitted, THE OCR_Engine SHALL extract the total amount from the bill image
2. WHEN a Bill_Screenshot is submitted, THE OCR_Engine SHALL extract a description from the bill image
3. WHEN a Flight or Cab Bill_Screenshot is submitted, THE OCR_Engine SHALL extract the origin and destination locations
4. WHEN a Hotel Bill_Screenshot is submitted, THE OCR_Engine SHALL extract the hotel name and stay dates
5. WHEN a Food Bill_Screenshot is submitted, THE OCR_Engine SHALL extract the date of the bill
6. WHEN a Flight or Cab Bill_Screenshot is submitted, THE OCR_Engine SHALL extract the date of travel
7. IF the OCR_Engine fails to extract required data from a Bill_Screenshot, THEN THE Backend SHALL return a descriptive error message identifying the bill and the missing field

### Requirement 3: Excel Template Population

**User Story:** As a user, I want the extracted bill data to be filled into the Excel template correctly, so that I can submit a properly formatted reimbursement claim.

#### Acceptance Criteria

1. THE Excel_Generator SHALL read the Template_File as the base for generating the output
2. THE Excel_Generator SHALL assign exactly one Row per Bill_Screenshot; no two amounts SHALL share a single Row
3. WHEN a Flight or Cab bill is processed, THE Excel_Generator SHALL write the amount in column J of the assigned Row
4. WHEN a Flight or Cab bill is processed, THE Excel_Generator SHALL write a description including FROM and TO destinations in column D of the assigned Row
5. WHEN a Flight or Cab bill is processed, THE Excel_Generator SHALL write the travel date in column C of the assigned Row
6. WHEN a Hotel bill is processed, THE Excel_Generator SHALL write the amount in column K of the assigned Row
7. WHEN a Hotel bill is processed, THE Excel_Generator SHALL write the hotel name as the description in column D of the assigned Row
8. WHEN a Hotel bill is processed, THE Excel_Generator SHALL write the stay dates in column C of the assigned Row
9. WHEN a Food bill is processed, THE Excel_Generator SHALL write the amount in column L of the assigned Row
10. WHEN a Food bill is processed, THE Excel_Generator SHALL write a sequential label ("food bill 1", "food bill 2", etc.) as the description in column D of the assigned Row
11. WHEN a Food bill is processed, THE Excel_Generator SHALL write the bill date in column C of the assigned Row

### Requirement 4: Excel File Download

**User Story:** As a user, I want to download the filled Excel file, so that I can submit it for reimbursement approval.

#### Acceptance Criteria

1. WHEN all uploaded Bill_Screenshots have been processed, THE Web_App SHALL generate a filled Excel file based on the Template_File
2. WHEN the filled Excel file is ready, THE Frontend SHALL present a download button to the user
3. WHEN the user clicks the download button, THE Frontend SHALL initiate a browser download of the filled Excel file
4. THE Excel_Generator SHALL preserve all existing formatting and structure from the Template_File in the output file

### Requirement 5: Upload Validation

**User Story:** As a user, I want the system to validate my uploads, so that only valid bill screenshots are processed.

#### Acceptance Criteria

1. WHEN a user uploads a file, THE Frontend SHALL validate that the file type is an image format (PNG, JPG, JPEG)
2. IF a user uploads a non-image file, THEN THE Frontend SHALL display an error message stating the accepted file formats
3. WHEN a user attempts to submit without uploading any files across all categories, THE Frontend SHALL display a message requesting at least one bill upload

### Requirement 6: Processing Status Feedback

**User Story:** As a user, I want to see the processing status of my uploads, so that I know when the Excel file is ready.

#### Acceptance Criteria

1. WHEN bill processing begins, THE Frontend SHALL display a loading indicator
2. WHILE bills are being processed, THE Frontend SHALL remain responsive and prevent duplicate submissions
3. WHEN processing completes successfully, THE Frontend SHALL display a success message
4. IF processing fails for one or more bills, THEN THE Frontend SHALL display error details identifying which bills failed and the reason
