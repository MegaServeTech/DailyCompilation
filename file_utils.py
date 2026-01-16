import re, os, shutil
from datetime import datetime
import pandas as pd
import tkinter as tk
from tkinter import filedialog

def fetch_file(f, temp_dir, folder_mode):
    """
    Handles file retrieval:
    - Google Drive → download using GetContentFile
    - Local Folder → copy from local path
    """
    file_path = os.path.join(temp_dir, f['title'])

    if folder_mode == "drive":
        f.GetContentFile(file_path)
    else:
        # LOCAL MODE
        local_src = f['id']        # full local path from list_local_folder()
        shutil.copy(local_src, file_path)

    return file_path

def choose_local_folder():
    """Open a folder picker dialog and return selected local folder path"""
    root = tk.Tk()
    root.withdraw()
    path = filedialog.askdirectory(title="Select Local Folder")
    root.destroy()

    if not path:
        raise ValueError("❌ No folder selected.")
    return path


def list_local_folder(path):
    """
    Returns a Google-Drive-like file listing for LOCAL folders.
    Matches the structure used by pydrive2.
    """
    out = []
    for f in os.listdir(path):
        full = os.path.join(path, f)
        out.append({
            "title": f,
            "id": full,                              # LOCAL: use path instead of Drive ID
            "mimeType": "folder" if os.path.isdir(full) else "file"
        })
    return out

def clean_header(header):
    return [str(col).strip().replace("\n", " ") for col in header]

def extract_date_from_filename(filename):
    """
    Extracts date if filename contains DD MMM YYYY or DD MMMM YYYY.
    Example: '13 SEP 2025' or '13 SEPTEMBER 2025'.
    """
    match = re.search(r'(\d{1,2})\s([A-Za-z]+)\s(\d{4})', filename)
    if not match:
        return "Unknown"
    date_str = " ".join(match.groups())
    return parse_date_string(date_str)

def find_col(df: pd.DataFrame, candidates):
    cols_norm = {c.strip().lower(): c for c in df.columns}
    for cand in candidates:
        k = cand.strip().lower()
        if k in cols_norm:
            return cols_norm[k]
    cols_norm2 = {c.strip().lower().replace(" ", "").replace("_", ""): c for c in df.columns}
    for cand in candidates:
        k = cand.strip().lower().replace(" ", "").replace("_", "")
        if k in cols_norm2:
            return cols_norm2[k]
    return None

def parse_expiry_context(ctx: str):
    if not ctx:
        return "NIFTY", "0DTE"
    parts = re.split(r'\s+', ctx.strip())
    parts = [p.strip().upper() for p in parts if p.strip()]
    idx, dte = None, None
    for p in parts:
        if re.fullmatch(r'[01]DTE', p):
            dte = p
        elif re.fullmatch(r'[A-Z]+', p) and p not in {"DTE"}:
            idx = p
    if idx is None and dte is None and len(parts) == 2:
        a, b = parts
        if re.fullmatch(r'[01]DTE', a): dte, idx = a, b
        elif re.fullmatch(r'[01]DTE', b): idx, dte = a, b
    return idx or "CHECK", dte or "CHECK"

def parse_date_string(date_str: str) -> str:
    """
    Accepts DD MMM YYYY or DD MMMM YYYY (case-insensitive).
    Returns date in DD-MM-YYYY format, or 'Unknown' if not valid.
    """
    for fmt in ("%d %b %Y", "%d %B %Y"):
        try:
            return datetime.strptime(date_str.strip(), fmt).strftime("%d-%m-%Y")
        except ValueError:
            continue
    return "Unknown"