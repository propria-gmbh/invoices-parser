# PDF Invoice Automation

This application monitors an `Inbox` folder (Local or Google Drive) for PDF invoices, extracts data (Date, Vendor, Amount) using Google Gemini AI, renames the files, and moves them to a `Processed` folder. It also maintains a CSV log of all transactions.

## Features

*   **Dual Mode Monitoring**:
    *   **Local**: Monitors a local directory.
    *   **Google Drive**: Monitors a specific Google Drive folder.
*   **AI Extraction**: Uses Google Gemini 2.0 Flash to parse invoice details.
*   **Renaming**: Renames files to `YYYYMMDD [Vendor] [Amount Currency].pdf`.
*   **GUI Dashboard**: Streamlit interface to configure and control the watcher.
*   **Logging**: Tracks all processed files in `processed_log.csv`.

## Prerequisites

*   Python 3.9+
*   A Google Cloud API Key with access to Gemini API.
*   (Optional) Google Cloud Service Account for Drive integration.

## Setup

1.  **Clone the repository** (or download the files).
2.  **Install dependencies**:
    ```bash
    pip install -r requirements.txt
    ```
3.  **Set your Google API Key** (for Gemini):
    *   **Linux/Mac**: `export GOOGLE_API_KEY="your_api_key_here"`
    *   **Windows**: `set GOOGLE_API_KEY=your_api_key_here`

## Google Drive Setup (Optional)

To use the Google Drive mode:
1.  Create a project in [Google Cloud Console](https://console.cloud.google.com/).
2.  Enable the **Google Drive API**.
3.  Create a **Service Account**:
    *   Go to IAM & Admin > Service Accounts.
    *   Create a new service account.
    *   Create a JSON Key for this account and download it.
4.  **Share your Drive Folder**:
    *   Go to Google Drive.
    *   Right-click the folder you want to watch (`Inbox`).
    *   Share it with the email address of the Service Account (found in the JSON file).

## Usage

Run the Streamlit app:
```bash
streamlit run app.py
```

### Modes

*   **Local**: Simple folder monitoring on your machine.
*   **Google Drive**:
    *   Select "Google Drive" in the sidebar.
    *   Paste the content of your Service Account JSON key.
    *   Enter the Folder ID of the `Inbox` folder on Drive (you can find this in the URL of the folder: `drive.google.com/drive/folders/YOUR_FOLDER_ID`).
    *   Click **Start Drive Watcher**.

## Directory Structure

*   `Inbox/` (Local or Drive): Place new PDF invoices here.
*   `Processed/`: Successfully renamed and moved files appear here.
*   `Errors/`: Files that failed processing appear here.
*   `processed_log.csv`: Log of all actions (stored locally).
