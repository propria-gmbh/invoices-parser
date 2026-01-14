import os
import io
import json
import logging
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload, MediaFileUpload

# Scopes required for Drive API
SCOPES = ['https://www.googleapis.com/auth/drive']

class DriveClient:
    def __init__(self, service_account_json):
        """Initializes the Drive Client with Service Account credentials."""
        self.creds = None
        try:
            # Parse the JSON string or file path
            if isinstance(service_account_json, dict):
                info = service_account_json
            elif os.path.exists(service_account_json):
                with open(service_account_json, 'r') as f:
                    info = json.load(f)
            else:
                 # Assume it's a JSON string
                info = json.loads(service_account_json)

            self.creds = service_account.Credentials.from_service_account_info(
                info, scopes=SCOPES)
            self.service = build('drive', 'v3', credentials=self.creds)
            logging.info("Drive Client initialized successfully.")
        except Exception as e:
            logging.error(f"Failed to initialize Drive Client: {e}")
            raise

    def list_pdfs_in_folder(self, folder_id):
        """Lists PDF files in the specified folder."""
        query = f"'{folder_id}' in parents and mimeType = 'application/pdf' and trashed = false"
        try:
            results = self.service.files().list(
                q=query, pageSize=100, fields="nextPageToken, files(id, name, mimeType)").execute()
            items = results.get('files', [])
            return items
        except Exception as e:
            logging.error(f"Error listing files: {e}")
            return []

    def download_file(self, file_id, local_path):
        """Downloads a file from Drive to a local path."""
        try:
            request = self.service.files().get_media(fileId=file_id)
            fh = io.FileIO(local_path, 'wb')
            downloader = MediaIoBaseDownload(fh, request)
            done = False
            while done is False:
                status, done = downloader.next_chunk()
            logging.info(f"Downloaded file {file_id} to {local_path}")
            return True
        except Exception as e:
            logging.error(f"Error downloading file {file_id}: {e}")
            return False

    def create_folder_if_not_exists(self, parent_id, folder_name):
        """Creates a subfolder in the given parent folder if it doesn't exist."""
        query = f"'{parent_id}' in parents and name = '{folder_name}' and mimeType = 'application/vnd.google-apps.folder' and trashed = false"
        try:
            results = self.service.files().list(q=query, fields="files(id, name)").execute()
            items = results.get('files', [])
            if items:
                return items[0]['id']
            
            # Create folder
            file_metadata = {
                'name': folder_name,
                'mimeType': 'application/vnd.google-apps.folder',
                'parents': [parent_id]
            }
            file = self.service.files().create(body=file_metadata, fields='id').execute()
            logging.info(f"Created folder '{folder_name}' with ID: {file.get('id')}")
            return file.get('id')
        except Exception as e:
            logging.error(f"Error creating folder {folder_name}: {e}")
            return None

    def move_and_rename_file(self, file_id, new_name, parent_id):
        """Renames a file and moves it to a new parent folder."""
        try:
            # Retrieve the existing parents to remove them
            file = self.service.files().get(fileId=file_id, fields='parents').execute()
            previous_parents = ",".join(file.get('parents'))
            
            # Update the file
            self.service.files().update(
                fileId=file_id,
                body={'name': new_name},
                addParents=parent_id,
                removeParents=previous_parents,
                fields='id, parents'
            ).execute()
            logging.info(f"Moved and renamed file {file_id} to {new_name}")
            return True
        except Exception as e:
            logging.error(f"Error moving/renaming file {file_id}: {e}")
            return False
