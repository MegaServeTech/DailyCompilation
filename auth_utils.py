from pydrive2.auth import GoogleAuth
from pydrive2.drive import GoogleDrive
import os, re

def authenticate_drive():
    gauth = GoogleAuth()
    if not os.path.isfile("client_secrets.json"):
        raise FileNotFoundError("Missing 'client_secrets.json'.")
    gauth.LoadClientConfigFile("client_secrets.json")
    gauth.LocalWebserverAuth()
    return GoogleDrive(gauth)

def extract_folder_id(drive_link):
    pattern = r'(?:folders/|id=)([a-zA-Z0-9_-]+)'
    match = re.search(pattern, drive_link)
    if not match:
        raise ValueError("Invalid Google Drive folder link.")
    return match.group(1)