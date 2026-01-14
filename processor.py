import os
import shutil
import datetime
import json
import logging
import csv
import pdfplumber
import google.generativeai as genai
from pathlib import Path
from db_utils import db_handler

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Configuration
INBOX_DIR = "Inbox"
PROCESSED_DIR = "Processed"
ERRORS_DIR = "Errors"

# Initialize Gemini
API_KEY = os.environ.get("GOOGLE_API_KEY")
if API_KEY:
    genai.configure(api_key=API_KEY)
else:
    logging.warning("GOOGLE_API_KEY not found in environment variables.")

def extract_text_from_pdf(filepath):
    """Extracts text from a PDF file using pdfplumber."""
    text = ""
    try:
        with pdfplumber.open(filepath) as pdf:
            for page in pdf.pages:
                text += page.extract_text() or ""
    except Exception as e:
        logging.error(f"Error extracting text from {filepath}: {e}")
        return None
    return text

def parse_invoice_with_gemini(text):
    """Sends text to Gemini API to extract date, vendor, and amount."""
    if not API_KEY:
        raise ValueError("API Key is missing")

    model = genai.GenerativeModel('gemini-2.0-flash')
    
    prompt = """
    Extract the following information from the invoice text below.
    Return the output strictly as a JSON object with the following keys:
    - "date": The invoice date in YYYY-MM-DD format.
    - "vendor": The vendor or counterparty name (shortened to 1-2 words).
    - "amount": The total amount (numeric value).
    - "currency": The currency code (e.g., USD, EUR), if found. If not found, use an empty string.

    Text:
    """ + text

    try:
        response = model.generate_content(prompt)
        # Clean up response to ensure it's valid JSON
        content = response.text.strip()
        if content.startswith("```json"):
            content = content[7:-3].strip()
        elif content.startswith("```"):
             content = content[3:-3].strip()
        
        data = json.loads(content)
        return data
    except Exception as e:
        logging.error(f"Error parsing with Gemini: {e}")
        return None

def construct_new_filename(data):
    """Constructs the new filename based on extracted data."""
    date_str = data.get("date", "").replace("-", "") # YYYYMMDD
    vendor = data.get("vendor", "Unknown")
    amount = data.get("amount", "0.00")
    currency = data.get("currency", "")
    
    amount_str = f"{amount} {currency}".strip()
    
    new_filename = f"{date_str} [{vendor}] [{amount_str}].pdf"
    
    # Sanitize filename
    new_filename = "".join([c for c in new_filename if c.isalnum() or c in " .-_[]"])
    return new_filename, amount_str

def log_transaction(original_name, new_name, date, vendor, amount, status="Success"):
    """Logs the transaction using DBHandler."""
    db_handler.log_transaction(original_name, new_name, date, vendor, amount, status)

def process_file(filepath):
    """Orchestrates the processing of a single file."""
    filename = os.path.basename(filepath)
    logging.info(f"Processing file: {filename}")

    # Ensure directories exist
    os.makedirs(PROCESSED_DIR, exist_ok=True)
    os.makedirs(ERRORS_DIR, exist_ok=True)

    text = extract_text_from_pdf(filepath)
    if not text:
        logging.error("Failed to extract text.")
        shutil.move(filepath, os.path.join(ERRORS_DIR, filename))
        log_transaction(filename, "", "", "", "", "Failed: Text Extraction")
        return

    data = parse_invoice_with_gemini(text)
    if not data or not all(k in data for k in ["date", "vendor", "amount"]):
        logging.error("Failed to parse data with Gemini.")
        shutil.move(filepath, os.path.join(ERRORS_DIR, filename))
        log_transaction(filename, "", "", "", "", "Failed: API Parsing")
        return

    # Construct new filename
    new_filename, amount_str = construct_new_filename(data)
    
    new_filepath = os.path.join(PROCESSED_DIR, new_filename)
    
    # Handle duplicate filenames
    if os.path.exists(new_filepath):
        base, ext = os.path.splitext(new_filename)
        timestamp = datetime.datetime.now().strftime("%H%M%S")
        new_filename = f"{base}_{timestamp}{ext}"
        new_filepath = os.path.join(PROCESSED_DIR, new_filename)

    try:
        shutil.move(filepath, new_filepath)
        logging.info(f"File moved to {new_filepath}")
        log_transaction(filename, new_filename, data.get("date"), data.get("vendor"), amount_str)
    except Exception as e:
        logging.error(f"Error moving file: {e}")
        log_transaction(filename, "", "", "", "", f"Failed: Move Error {e}")

if __name__ == "__main__":
    # Test run if executed directly
    import sys
    if len(sys.argv) > 1:
        process_file(sys.argv[1])
    else:
        print("Usage: python processor.py <path_to_pdf>")
