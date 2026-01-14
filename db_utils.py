import os
import csv
import datetime
import logging
from google.cloud import firestore

# Configuration
LOG_FILE = "processed_log.csv"
FIRESTORE_COLLECTION = "invoices_log"

class DBHandler:
    def __init__(self):
        self.use_firestore = False
        self.db = None
        
        # Check if we should use Firestore
        # Usually checking if specific env vars exist or if explicitly enabled
        # For this setup, we'll try to initialize Firestore if GOOGLE_APPLICATION_CREDENTIALS or PROJECT_ID is set
        # and fallback to CSV if it fails.
        if os.environ.get("USE_FIRESTORE", "false").lower() == "true":
             try:
                 self.db = firestore.Client()
                 self.use_firestore = True
                 logging.info("Firestore initialized successfully.")
             except Exception as e:
                 logging.warning(f"Failed to initialize Firestore, falling back to CSV: {e}")

    def log_transaction(self, original_name, new_name, date, vendor, amount, status="Success"):
        """Logs a transaction to either Firestore or CSV."""
        record = {
            "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "original_name": original_name,
            "new_name": new_name,
            "date": date,
            "vendor": vendor,
            "amount": amount,
            "status": status
        }

        if self.use_firestore:
            try:
                self.db.collection(FIRESTORE_COLLECTION).add(record)
                logging.info(f"Logged to Firestore: {record}")
            except Exception as e:
                logging.error(f"Error logging to Firestore: {e}")
        else:
            self._log_to_csv(record)

    def _log_to_csv(self, record):
        """Helper to log to CSV."""
        file_exists = os.path.isfile(LOG_FILE)
        with open(LOG_FILE, mode='a', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            if not file_exists:
                writer.writerow(["Timestamp", "Original Filename", "New Filename", "Date", "Vendor", "Amount", "Status"])
            
            writer.writerow([
                record["timestamp"],
                record["original_name"],
                record["new_name"],
                record["date"],
                record["vendor"],
                record["amount"],
                record["status"]
            ])

    def get_logs(self, limit=50):
        """Retrieves logs from Firestore or CSV."""
        if self.use_firestore:
            try:
                # Get latest logs
                docs = self.db.collection(FIRESTORE_COLLECTION)\
                    .order_by("timestamp", direction=firestore.Query.DESCENDING)\
                    .limit(limit)\
                    .stream()
                
                logs = []
                for doc in docs:
                    data = doc.to_dict()
                    logs.append(data)
                return logs
            except Exception as e:
                logging.error(f"Error fetching logs from Firestore: {e}")
                return []
        else:
            return self._get_logs_from_csv(limit)

    def _get_logs_from_csv(self, limit):
        if not os.path.exists(LOG_FILE):
            return []
        
        try:
            logs = []
            with open(LOG_FILE, mode='r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    # Normalize keys to match Firestore structure (lowercase, underscores)
                    logs.append({
                        "timestamp": row.get("Timestamp"),
                        "original_name": row.get("Original Filename"),
                        "new_name": row.get("New Filename"),
                        "date": row.get("Date"),
                        "vendor": row.get("Vendor"),
                        "amount": row.get("Amount"),
                        "status": row.get("Status")
                    })
            # Sort descending by timestamp
            logs.sort(key=lambda x: x['timestamp'], reverse=True)
            return logs[:limit]
        except Exception as e:
            logging.error(f"Error reading CSV logs: {e}")
            return []

# Singleton instance
db_handler = DBHandler()
