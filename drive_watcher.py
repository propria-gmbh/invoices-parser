import time
import os
import logging
import processor
import tempfile
import threading
from drive_utils import DriveClient

class DriveWatcher:
    def __init__(self, service_account_json, folder_id, poll_interval=10):
        self.client = DriveClient(service_account_json)
        self.folder_id = folder_id
        self.poll_interval = poll_interval
        self.running = False
        self.thread = None

    def start(self):
        """Starts the polling loop in a separate thread."""
        if self.running:
            return
        self.running = True
        self.thread = threading.Thread(target=self._poll_loop, daemon=True)
        self.thread.start()
        logging.info(f"Drive Watcher started for folder {self.folder_id}")

    def stop(self):
        """Stops the polling loop."""
        self.running = False
        if self.thread:
            self.thread.join()
        logging.info("Drive Watcher stopped")

    def _poll_loop(self):
        """Main polling loop."""
        # Ensure Processed and Errors folders exist on Drive
        processed_folder_id = self.client.create_folder_if_not_exists(self.folder_id, "Processed")
        errors_folder_id = self.client.create_folder_if_not_exists(self.folder_id, "Errors")

        while self.running:
            try:
                files = self.client.list_pdfs_in_folder(self.folder_id)
                for file_item in files:
                    if not self.running: 
                        break
                    self._process_drive_file(file_item, processed_folder_id, errors_folder_id)
            except Exception as e:
                logging.error(f"Error in Drive poll loop: {e}")
            
            # Sleep in small increments to allow responsive stop
            for _ in range(self.poll_interval):
                if not self.running:
                    break
                time.sleep(1)

    def _process_drive_file(self, file_item, processed_id, errors_id):
        file_id = file_item['id']
        file_name = file_item['name']
        logging.info(f"Processing Drive file: {file_name} ({file_id})")

        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = os.path.join(temp_dir, file_name)
            
            # Download
            if not self.client.download_file(file_id, temp_path):
                return # Skip if download fails

            # Process (Extract)
            text = processor.extract_text_from_pdf(temp_path)
            if not text:
                 logging.error(f"Failed to extract text from {file_name}")
                 self.client.move_and_rename_file(file_id, file_name, errors_id)
                 processor.log_transaction(file_name, "", "", "", "", "Failed: Text Extraction")
                 return

            # Parse with Gemini
            data = processor.parse_invoice_with_gemini(text)
            if not data or not all(k in data for k in ["date", "vendor", "amount"]):
                logging.error(f"Failed to parse data for {file_name}")
                self.client.move_and_rename_file(file_id, file_name, errors_id)
                processor.log_transaction(file_name, "", "", "", "", "Failed: API Parsing")
                return

            # Construct new filename
            new_filename, amount_str = processor.construct_new_filename(data)

            # Rename and Move on Drive
            if self.client.move_and_rename_file(file_id, new_filename, processed_id):
                processor.log_transaction(file_name, new_filename, data.get("date"), data.get("vendor"), amount_str)
            else:
                processor.log_transaction(file_name, "", "", "", "", "Failed: Drive Update")
