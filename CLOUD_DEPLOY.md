# Deploying to Google Cloud

This guide explains how to deploy the **Invoice Parser** to Google Cloud Run using Artifact Registry, Cloud Build, and Firestore.

## Architecture

*   **Cloud Run**: Hosts the Streamlit application.
*   **Firestore**: Stores execution logs (replacing local CSV files).
*   **Google Drive**: Acts as the "Inbox" and "Processed" storage.
*   **Artifact Registry**: Stores the Docker container image.
*   **Cloud Build**: Builds and deploys the container.

## Prerequisites

1.  **Google Cloud Project**: Create a new project.
2.  **Billing**: Enable billing for the project.
3.  **APIs**: Enable the following APIs:
    *   Cloud Run API
    *   Artifact Registry API
    *   Cloud Build API
    *   Google Drive API
    *   Firestore API
    *   Generative Language API (Gemini)

## Setup Steps

### 1. Initialize Firestore
1.  Go to the [Firestore Console](https://console.cloud.google.com/firestore).
2.  Click **Create Database**.
3.  Select **Native Mode**.
4.  Choose a location (e.g., `us-central1`).
5.  Click **Create**.

### 2. Prepare Configuration
You need two key pieces of information:
*   **Gemini API Key**: `GOOGLE_API_KEY`.
*   **Service Account for Drive**: Create a Service Account, download the JSON key, and share your "Inbox" Drive folder with its email.

### 3. Build and Deploy

You can deploy using the `gcloud` CLI.

#### a. Authenticate
```bash
gcloud auth login
gcloud config set project YOUR_PROJECT_ID
```

#### b. Submit Build
```bash
gcloud builds submit --tag gcr.io/YOUR_PROJECT_ID/invoice-parser
```

#### c. Deploy to Cloud Run
Replace the placeholders with your actual values.
*   `YOUR_DRIVE_FOLDER_ID`: The ID of the Drive folder to watch.
*   `YOUR_GEMINI_API_KEY`: Your Google AI Studio API key.

```bash
gcloud run deploy invoice-parser \
  --image gcr.io/YOUR_PROJECT_ID/invoice-parser \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --min-instances 1 \
  --cpu-boost \
  --no-cpu-throttling \
  --set-env-vars="RUNNING_IN_CLOUD=true" \
  --set-env-vars="USE_FIRESTORE=true" \
  --set-env-vars="DRIVE_FOLDER_ID=YOUR_DRIVE_FOLDER_ID" \
  --set-env-vars="GOOGLE_API_KEY=YOUR_GEMINI_API_KEY"
```

**Important Flags**:
*   `--no-cpu-throttling`: This is crucial! It ensures the background watcher thread keeps running even when the UI is not processing a request.
*   `--min-instances 1`: Keeps at least one instance alive to monitor the folder continuously.

### 4. Provide Credentials
For the Service Account (Drive access), you have two options:

**Option A: Secret Manager (Recommended)**
1.  Upload your `credentials.json` to Secret Manager.
2.  Mount it as a volume in Cloud Run or pass it as an environment variable.

**Option B: Paste in UI (Simple)**
1.  Open the deployed Cloud Run URL.
2.  The app will be in "Google Drive" mode.
3.  Paste your Service Account JSON content into the sidebar field if not pre-configured via Env Vars.

## Verification
1.  Open the Cloud Run URL.
2.  Ensure "Google Drive" mode is active.
3.  Click **Start Drive Watcher**.
4.  Upload a PDF to the shared Drive folder.
5.  Check the logs in the UI (fetched from Firestore) or the Cloud Run logs.
