import unittest
from unittest.mock import MagicMock, patch
import processor
import app
from db_utils import DBHandler

class TestDBUtils(unittest.TestCase):
    def setUp(self):
        # Reset singleton if needed, though mocking is safer
        pass

    @patch('db_utils.firestore.Client')
    def test_firestore_init(self, mock_client):
        with patch.dict('os.environ', {'USE_FIRESTORE': 'true'}):
            handler = DBHandler()
            self.assertTrue(handler.use_firestore)
            mock_client.assert_called_once()

    def test_csv_fallback(self):
        with patch.dict('os.environ', {'USE_FIRESTORE': 'false'}):
            handler = DBHandler()
            self.assertFalse(handler.use_firestore)

    @patch('db_utils.csv.writer')
    @patch('builtins.open')
    def test_log_csv(self, mock_open, mock_writer):
        handler = DBHandler() # Defaults to csv since env var not set
        handler.log_transaction("orig", "new", "2023-01-01", "Vendor", "100", "Success")
        mock_open.assert_called()
        
    @patch('db_utils.firestore.Client')
    def test_log_firestore(self, mock_client):
        mock_db = mock_client.return_value
        with patch.dict('os.environ', {'USE_FIRESTORE': 'true'}):
            handler = DBHandler()
            handler.log_transaction("orig", "new", "2023-01-01", "Vendor", "100", "Success")
            mock_db.collection.assert_called_with("invoices_log")
            mock_db.collection.return_value.add.assert_called()

if __name__ == "__main__":
    unittest.main()
