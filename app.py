import streamlit as st
import pandas as pd
import os
import time
import watcher
import drive_watcher
from db_utils import db_handler

st.set_page_config(page_title="Invoice Parser", layout="wide")

st.title("📄 PDF Invoice Automation")

# Initialize session state
if 'observer' not in st.session_state:
    st.session_state['observer'] = None
if 'drive_watcher' not in st.session_state:
    st.session_state['drive_watcher'] = None
if 'is_running' not in st.session_state:
    st.session_state['is_running'] = False
if 'mode' not in st.session_state:
    st.session_state['mode'] = 'Local'

# Check if running in Cloud
IS_CLOUD = os.environ.get("RUNNING_IN_CLOUD", "false").lower() == "true"

# Sidebar Controls
st.sidebar.header("Configuration")

# Mode Selection
if IS_CLOUD:
    st.session_state['mode'] = 'Google Drive'
    mode = 'Google Drive'
    st.sidebar.info("Running in Cloud Mode (Local Watcher disabled)")
else:
    mode = st.sidebar.radio("Select Mode", ("Local", "Google Drive"), key="mode_radio")
    st.session_state['mode'] = mode

def start_local():
    if not st.session_state['is_running']:
        st.session_state['observer'] = watcher.start_watcher()
        st.session_state['is_running'] = True
        st.success("Local Watcher started.")

def stop_local():
    if st.session_state['is_running'] and st.session_state['observer']:
        watcher.stop_watcher(st.session_state['observer'])
        st.session_state['observer'] = None
        st.session_state['is_running'] = False
        st.success("Local Watcher stopped.")

def start_drive(creds, folder_id):
    if not st.session_state['is_running']:
        try:
            dw = drive_watcher.DriveWatcher(creds, folder_id)
            dw.start()
            st.session_state['drive_watcher'] = dw
            st.session_state['is_running'] = True
            st.success("Drive Watcher started.")
        except Exception as e:
            st.error(f"Failed to start Drive Watcher: {e}")

def stop_drive():
    if st.session_state['is_running'] and st.session_state['drive_watcher']:
        st.session_state['drive_watcher'].stop()
        st.session_state['drive_watcher'] = None
        st.session_state['is_running'] = False
        st.success("Drive Watcher stopped.")

# Mode Specific Controls
if mode == "Local":
    st.sidebar.markdown("### Local Settings")
    st.sidebar.info("Monitors `Inbox` folder in current directory.")
    
    if st.session_state['is_running']:
        if st.sidebar.button("Stop Watcher"):
            stop_local()
            st.rerun()
    else:
        if st.sidebar.button("Start Watcher"):
            start_local()
            st.rerun()

elif mode == "Google Drive":
    st.sidebar.markdown("### Drive Settings")
    
    # Try to load credentials from Env
    env_creds = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS_JSON")
    # Alternatively check standard file path
    env_creds_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
    
    initial_creds = ""
    if env_creds:
        initial_creds = env_creds
    elif env_creds_path and os.path.exists(env_creds_path):
        with open(env_creds_path, 'r') as f:
            initial_creds = f.read()

    creds_input = st.sidebar.text_area("Service Account JSON", value=initial_creds, help="Paste the content of your credentials.json here (or set GOOGLE_APPLICATION_CREDENTIALS_JSON env var)")
    
    env_folder_id = os.environ.get("DRIVE_FOLDER_ID", "")
    folder_id = st.sidebar.text_input("Folder ID", value=env_folder_id, help="The ID of the Google Drive folder to watch")
    
    if st.session_state['is_running']:
        if st.sidebar.button("Stop Drive Watcher"):
            stop_drive()
            st.rerun()
    else:
        if st.sidebar.button("Start Drive Watcher"):
            if not creds_input or not folder_id:
                st.error("Please provide Credentials and Folder ID.")
            else:
                start_drive(creds_input, folder_id)
                st.rerun()

# Status Indicator
status_text = "Running" if st.session_state['is_running'] else "Stopped"
status_color = "green" if st.session_state['is_running'] else "red"
st.sidebar.markdown(f"Status: **:{status_color}[{status_text}]**")


# Main Area: Logs
st.header("Processed Invoices Log")

if st.button("Refresh Log"):
    st.rerun()

logs = db_handler.get_logs()
if logs:
    try:
        df = pd.DataFrame(logs)
        # Rename columns for display if needed or ensure they match what was there before
        # Firestore logs are keys: timestamp, original_name, new_name, date, vendor, amount, status
        # We can map them to Title Case for better UI
        df = df.rename(columns={
            "timestamp": "Timestamp",
            "original_name": "Original Filename",
            "new_name": "New Filename",
            "date": "Date",
            "vendor": "Vendor",
            "amount": "Amount",
            "status": "Status"
        })
        st.dataframe(df, use_container_width=True)
    except Exception as e:
        st.error(f"Error displaying logs: {e}")
else:
    st.info("No logs found yet. Process some files!")

# Instructions
st.markdown("---")
st.subheader("Instructions")

if mode == "Local":
    st.markdown("""
    1. Click **Start Watcher** to begin monitoring the `Inbox` folder.
    2. Drop PDF invoices into the `Inbox` folder.
    3. The application will rename and move them to `Processed`.
    """)
else:
    st.markdown("""
    1. Create a Google Cloud Project and enable **Google Drive API**.
    2. Create a **Service Account** and download the JSON key.
    3. Share your target Google Drive folder with the Service Account email.
    4. Paste the JSON key content and the Folder ID in the sidebar.
    5. Click **Start Drive Watcher**.
    """)
