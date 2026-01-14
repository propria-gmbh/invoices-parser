import unittest
from unittest.mock import MagicMock, patch
import os
import json
from drive_utils import DriveClient
from drive_watcher import DriveWatcher
import processor

class TestDriveIntegration(unittest.TestCase):
    
    @patch('drive_utils.build')
    @patch('drive_utils.service_account.Credentials.from_service_account_info')
    def test_drive_client_init(self, mock_creds, mock_build):
        # Test initialization with dict
        creds = {"type": "service_account", "project_id": "test"}
        client = DriveClient(creds)
        mock_creds.assert_called_once()
        mock_build.assert_called_once_with('drive', 'v3', credentials=mock_creds.return_value)
        self.assertIsNotNone(client.service)

    @patch('drive_utils.build')
    @patch('drive_utils.service_account.Credentials.from_service_account_info')
    def test_list_pdfs(self, mock_creds, mock_build):
        client = DriveClient({"test": "data"})
        mock_service = mock_build.return_value
        mock_files = mock_service.files.return_value
        mock_list = mock_files.list.return_value
        mock_list.execute.return_value = {
            'files': [{'id': '123', 'name': 'test.pdf'}]
        }
        
        files = client.list_pdfs_in_folder('folder_id')
        self.assertEqual(len(files), 1)
        self.assertEqual(files[0]['id'], '123')

    @patch('drive_watcher.DriveClient')
    @patch('processor.extract_text_from_pdf')
    @patch('processor.parse_invoice_with_gemini')
    @patch('processor.log_transaction')
    def test_drive_watcher_process(self, mock_log, mock_gemini, mock_extract, MockDriveClient):
        # Setup Mocks
        mock_client = MockDriveClient.return_value
        
        # Mock Create Folder
        mock_client.create_folder_if_not_exists.return_value = 'processed_folder_id'
        
        # Mock Download (return True)
        mock_client.download_file.return_value = True
        
        # Mock Extract and Parse
        mock_extract.return_value = "Mock Text"
        mock_gemini.return_value = {
            "date": "2023-10-25",
            "vendor": "TestVendor",
            "amount": 100.00,
            "currency": "USD"
        }
        
        # Mock Move/Rename (return True)
        mock_client.move_and_rename_file.return_value = True

        watcher = DriveWatcher({"test": "data"}, "folder_id")
        
        # Simulate processing one file
        file_item = {'id': 'file1', 'name': 'invoice.pdf'}
        watcher._process_drive_file(file_item, 'proc_id', 'err_id')
        
        # Verifications
        mock_client.download_file.assert_called()
        mock_extract.assert_called()
        mock_gemini.assert_called()
        
        # Check if move_and_rename was called with correct new name
        # Expected: 20231025 [TestVendor] [100.0 USD].pdf
        args, _ = mock_client.move_and_rename_file.call_args
        self.assertEqual(args[0], 'file1')
        self.assertIn('20231025 [TestVendor] [100.0 USD].pdf', args[1])
        self.assertEqual(args[2], 'proc_id')
        
        # Check log
        mock_log.assert_called()

if __name__ == "__main__":
    unittest.main()
