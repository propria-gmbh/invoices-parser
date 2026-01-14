import os
import time
import shutil
import unittest
from unittest.mock import patch, MagicMock
import watcher
import processor

class TestInvoiceSystem(unittest.TestCase):
    def setUp(self):
        # Ensure directories exist and are clean
        self.inbox = "Inbox"
        self.processed = "Processed"
        self.errors = "Errors"
        
        for d in [self.inbox, self.processed, self.errors]:
            if os.path.exists(d):
                shutil.rmtree(d)
            os.makedirs(d)

    def tearDown(self):
        # Cleanup
        if hasattr(self, 'observer'):
            watcher.stop_watcher(self.observer)

    @patch('processor.db_handler')
    @patch('processor.extract_text_from_pdf')
    @patch('processor.parse_invoice_with_gemini')
    def test_end_to_end_processing(self, mock_gemini, mock_extract, mock_db_handler):
        # Setup mocks
        mock_extract.return_value = "Mock Invoice Text"
        mock_gemini.return_value = {
            "date": "2023-10-25",
            "vendor": "TestVendor",
            "amount": 123.45,
            "currency": "USD"
        }

        # Start watcher
        self.observer = watcher.start_watcher(self.inbox)
        
        # Create a dummy PDF file in Inbox
        test_file = os.path.join(self.inbox, "invoice_001.pdf")
        with open(test_file, 'w') as f:
            f.write("dummy content")

        # Wait for processing (Watchdog + Processing time)
        time.sleep(3)

        # Check results
        expected_filename = "20231025 [TestVendor] [123.45 USD].pdf"
        expected_path = os.path.join(self.processed, expected_filename)
        
        # Check if file moved
        self.assertTrue(os.path.exists(expected_path), f"File not found at {expected_path}")
        self.assertFalse(os.path.exists(test_file), "Original file still in Inbox")

        # Check Log via Mock
        mock_db_handler.log_transaction.assert_called()
        args, _ = mock_db_handler.log_transaction.call_args
        self.assertEqual(args[0], "invoice_001.pdf")
        self.assertEqual(args[1], expected_filename)
        self.assertEqual(args[3], "TestVendor")

if __name__ == "__main__":
    unittest.main()
