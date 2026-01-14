import time
import logging
import os
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from processor import process_file

# Configuration
INBOX_DIR = "Inbox"

class InvoiceEventHandler(FileSystemEventHandler):
    def on_created(self, event):
        if event.is_directory:
            return
        if not event.src_path.lower().endswith(".pdf"):
            return
        
        logging.info(f"New file detected: {event.src_path}")
        # Small delay to ensure file write is complete
        time.sleep(1) 
        try:
            process_file(event.src_path)
        except Exception as e:
            logging.error(f"Error processing {event.src_path}: {e}")

def start_watcher(path=INBOX_DIR):
    """Starts the folder watcher."""
    if not os.path.exists(path):
        os.makedirs(path)
        
    event_handler = InvoiceEventHandler()
    observer = Observer()
    observer.schedule(event_handler, path, recursive=False)
    observer.start()
    logging.info(f"Watcher started on {path}")
    return observer

def stop_watcher(observer):
    """Stops the folder watcher."""
    if observer:
        observer.stop()
        observer.join()
        logging.info("Watcher stopped")

if __name__ == "__main__":
    # Standalone run
    obs = start_watcher()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        stop_watcher(obs)
