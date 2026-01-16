import os, shutil
import tempfile
from datetime import datetime
import pandas as pd
import re
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font

from auth_utils import authenticate_drive, extract_folder_id
from file_utils import parse_expiry_context, find_col, parse_date_string, choose_local_folder, list_local_folder, fetch_file
from orderbook import process_orderbook_csv
from gridlog import process_gridlog_csv, merge_wrapped_gridlog_rows
from summary import process_summary_excel, extract_mtm, fill_sl_from_running_users
from formatter import apply_format_to_sheet2
from categorizer import categorize_message

from file_utils import choose_local_folder, list_local_folder  # duplicate ok

# --------------------------------------
# 🔍 Extract only the INDEX from raw expiry text
# --------------------------------------

def extract_index_exact(text):
    """Extract index part EXACTLY as typed by user (case preserved)."""
    if not text:
        return ""
    # remove dte part only
    dte = extract_dte_exact(text)
    return text.replace(dte, "").strip() if dte else text.strip()

# --------------------------------------
# 🔍 Extract only the DTE part
# --------------------------------------

def extract_dte_exact(text):
    """Extract DTE EXACTLY as typed by user (case preserved)."""
    if not text:
        return ""
    m = re.search(r"\b(\d+\s*[dD][tT][eE]|weekly|Weekly|WEEKLY|monthly|Monthly|MONTHLY)\b", text)
    return m.group(1) if m else ""


# --------------------------------------
# 🔍 Extract only the INDEX from raw expiry text
# --------------------------------------
def extract_index(text):
    if not text or pd.isna(text):
        return ""

    txt = str(text).lower().strip()

    index_list = [
        "nifty", "banknifty", "sensex", "sens", "senx",
        "bnf", "nf", "fin nifty", "finnifty"
    ]

    for word in index_list:
        if word in txt:
            return word

    # Default: first token
    parts = txt.split()
    return parts[0] if parts else ""


# --------------------------------------
# 🔍 Extract only the DTE part
# --------------------------------------
def extract_dte(text):
    if not text or pd.isna(text):
        return ""

    txt = str(text).upper()

    m = re.search(r"\b(\d+DTE)\b", txt)
    if m:
        return m.group(1)

    expiry_words = ["WEEKLY", "MONTHLY"]
    for w in expiry_words:
        if w in txt:
            return w

    return ""


def find_raw_expiry_source_column(df):
    """
    Try to find a column in df that likely contains the raw expiry text.
    Exclude target columns 'index' and 'dte'.
    Returns column name or None.
    """
    candidates = []
    for c in df.columns:
        cl = c.lower()
        if cl in ("index", "dte"):
            continue
        # look for likely names
        if any(k in cl for k in ("original", "expiry", "exp", "expiry_text", "exp_text", "expdate", "exp_date", "index_text")):
            candidates.append(c)
    # fallback: if there's a column explicitly called something like 'exp' or 'expiry'
    if candidates:
        return candidates[0]
    # If nothing found, return None
    return None

def main():

    print("\n📂 Select data source:")
    print("1️⃣  Google Drive")
    print("2️⃣  Local Folder")
    choice = input("Enter choice (1 or 2): ").strip()

    drive = None
    folder_id = None
    folder_path = None

    # GOOGLE DRIVE MODE
    if choice == "1":
        drive_link = input("🔗 Enter the Google Drive folder link: ").strip()
        folder_id = extract_folder_id(drive_link)
        drive = authenticate_drive()

        main_folder = drive.CreateFile({'id': folder_id})
        main_folder.FetchMetadata()
        folder_name = main_folder['title']

        all_files = drive.ListFile({
            'q': f"'{folder_id}' in parents and trashed=false"
        }).GetList()

        folder_mode = "drive"

    # LOCAL MODE
    elif choice == "2":
        folder_path = choose_local_folder()
        folder_name = os.path.basename(folder_path)
        all_files = list_local_folder(folder_path)
        folder_mode = "local"

    else:
        print("❌ Invalid selection. Choose 1 or 2.")
        return

    # --------------------------------------------------------
    #      🔥 USER ENTERED EXPIRY TEXT (NO CHANGE AT ALL) 🔥
    # --------------------------------------------------------
    original_expiry_text = input("🔢🗓️ Enter INDEX & EXPIRY (Example: 'NIFTY 0DTE' or 'SENSEX 1DTE'): ").strip()

    # Optional parse (not used for writing)
    parsed_index, parsed_dte = parse_expiry_context(original_expiry_text)
    # --------------------------------------------------------

    # DATE PARSING
    folder_date = parse_date_string(folder_name)
    if folder_date == "Unknown":
        print(f"⚠ Could not parse date from folder name: '{folder_name}'")
        folder_date = input("📅 Enter fallback date (DD-MM-YYYY): ").strip()

    print(f"📅 Using folder date: {folder_date}")

    # Reload folder list
    if folder_mode == "drive":
        all_files = drive.ListFile({'q': f"'{folder_id}' in parents and trashed=false"}).GetList()
    else:
        all_files = list_local_folder(folder_path)

    folder_map = {
        f['title'].lower().replace(" ", ""): f['id']
        for f in all_files
        if (
            folder_mode == "drive" and f['mimeType'] == 'application/vnd.google-apps.folder'
        ) or (
            folder_mode == "local" and f['mimeType'] == 'folder'
        )
    }

    with tempfile.TemporaryDirectory() as temp_dir:

        # ---------- SUMMARY ----------
        summary_df = pd.DataFrame()
        multileg_df = pd.DataFrame()
        legs_df = pd.DataFrame()
        summary_files_processed = 0
        mismatches = []

        if 'summary' in folder_map:
            sm_id = folder_map['summary']
            sm_files = drive.ListFile({'q': f"'{sm_id}' in parents and trashed=false"}).GetList() if folder_mode == "drive" else list_local_folder(sm_id)

            for f in sm_files:
                if f['title'].endswith(('.xlsx', '.xls')):
                    f_path = os.path.join(temp_dir, f['title'])

                    if folder_mode == "drive":
                        f.GetContentFile(f_path)
                    else:
                        shutil.copy(f['id'], f_path)

                    users_df, mdf, ldf, mismatch = process_summary_excel(f_path, f['title'], folder_date)

                    if users_df is not None:
                        summary_df = pd.concat([summary_df, users_df], ignore_index=True)
                        summary_files_processed += 1
                        if mismatch:
                            mismatches.append(f['title'])

                    if mdf is not None:
                        multileg_df = pd.concat([multileg_df, mdf], ignore_index=True)

                    if ldf is not None:
                        legs_df = pd.concat([legs_df, ldf], ignore_index=True)

        if summary_files_processed > 0:

            # 🔥 APPLY EXACT EXPIRY INPUT (NO MODIFICATION)
            summary_df["INDEX"] = original_expiry_text.upper()      

            summary_df.drop(columns=["P&L %"], errors="ignore", inplace=True)
            # insert Sq off Time just before INDEX
            try:
                idx = summary_df.columns.get_loc("INDEX")
                summary_df.insert(idx, "Sq off Time", "")
            except Exception:
                # fallback: append
                summary_df["Sq off Time"] = ""

            summary_df["MTM"] = summary_df["Realized P&L"]
            mask_algo = summary_df["ALGO"].isin([8, 19])
            summary_df.loc[mask_algo, "MTM"] = summary_df.loc[mask_algo, "REMARK"].apply(extract_mtm)

            summary_df["Unrealized P&L"] = summary_df["MTM"] - summary_df["Realized P&L"]
            summary_df.loc[summary_df["MTM"] == 0, "Unrealized P&L"] = 0

            # fill SL HIT
            ru_path = "running-users.csv"
            try:
                if os.path.isfile(ru_path):
                    summary_df = fill_sl_from_running_users(summary_df, ru_path)
                else:
                    summary_df["SL HIT/NOT"] = "NA"
            except:
                summary_df["SL HIT/NOT"] = "NA"

            gdf = summary_df[summary_df["UserID"] != "2176368"].copy()
            grouped = (
                gdf.groupby(["ALGO", "SERVER"], dropna=False)
                .agg({
                    "UserID": "nunique",
                    "SL HIT/NOT": lambda x: pd.to_numeric(x, errors="coerce").fillna(0).astype(int).sum(),
                    "MAX LOSS": "sum",
                    "ALLOCATION": "sum",
                    "Realized P&L": "sum",
                    "Unrealized P&L": "sum",
                    "MTM": "sum",
                })
                .rename(columns={"UserID": "No. of Users", "SL HIT/NOT": "No. of SL Hit Users"})
                .reset_index()
            )

            grouped["Return %"] = (
                grouped["Realized P&L"] / grouped["ALLOCATION"]
            ).replace([float('inf'), -float('inf')], 0).fillna(0).round(2)

            final_summary = pd.DataFrame()
            for algo in grouped["ALGO"].unique():
                sec = grouped[grouped["ALGO"] == algo].copy()
                sub = sec.drop(columns=["ALGO", "SERVER", "Return %"], errors="ignore").sum(numeric_only=True)
                sub["ALGO"] = "Sub-Total"
                sub["SERVER"] = int(sec["SERVER"].nunique())
                sub["Return %"] = round((sub.get("Realized P&L", 0) / sub.get("ALLOCATION", 0)) if sub.get("ALLOCATION", 0) else 0, 2)
                final_summary = pd.concat([final_summary, sec, pd.DataFrame([sub])], ignore_index=True)

            # Grand total
            subtotal_rows = final_summary[final_summary["ALGO"] == "Sub-Total"].copy()
            gt = subtotal_rows.drop(columns=["ALGO", "SERVER", "Return %"], errors="ignore").sum(numeric_only=True)
            gt["ALGO"] = "Grand Total"
            try:
                gt["SERVER"] = int(subtotal_rows["SERVER"].astype(int).sum())
            except Exception:
                gt["SERVER"] = subtotal_rows["SERVER"].sum() if "SERVER" in subtotal_rows else 0
            gt["Return %"] = round((gt.get("Realized P&L", 0) / gt.get("ALLOCATION", 0)) if gt.get("ALLOCATION", 0) else 0, 2)
            final_summary = pd.concat([final_summary, pd.DataFrame([gt])], ignore_index=True)

            f1 = f"Compiled_User_MTM_{folder_date}.xlsx"
            with pd.ExcelWriter(f1, engine="openpyxl") as writer:
                summary_df.to_excel(writer, sheet_name="Sheet1", index=False)
                final_summary.to_excel(writer, sheet_name="Sheet2", index=False)

            wb = load_workbook(f1)
            ws = wb["Sheet2"]
            title = f"Algo and Server wise Realized & Unrealized P&L ({folder_date})"
            ws.insert_rows(1)
            last_col = ws.max_column
            ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=last_col)
            c = ws.cell(row=1, column=1)
            c.value = title
            c.font = Font(size=11, bold=True, italic=True, underline='single')
            c.alignment = Alignment(horizontal="center")
            wb.save(f1)
            apply_format_to_sheet2(f1, sheet_name="Sheet2", save_as_new=False)

            print("✅ Saved", f1)

            if mismatches:
                print("\n⚠ SERVER mismatches found:")
                for f in mismatches:
                    print(" -", f)
            else:
                print("✔ All SERVER values match.")

            if not multileg_df.empty:
                f5 = f"Compiled_Multileg_Orders_{folder_date}.xlsx"
                multileg_df.to_excel(f5, index=False)
                print("✅ Saved", f5)

            if not legs_df.empty:
                f6 = f"Compiled_Legs_{folder_date}.xlsx"
                legs_df.to_excel(f6, index=False)
                print("✅ Saved", f6)

        # ---------- GRID LOG ----------
        gridlog_df = pd.DataFrame()
        merged_for_compile = pd.DataFrame()

        if 'gridlog' in folder_map:
            gl_id = folder_map['gridlog']
            gl_files = drive.ListFile({'q': f"'{gl_id}' in parents and trashed=false"}).GetList() if folder_mode == "drive" else list_local_folder(gl_id)

            for f in gl_files:
                if f['title'].endswith('.csv'):
                    f_path = fetch_file(f, temp_dir, folder_mode)
                    df = process_gridlog_csv(f_path, f['title'], folder_date)
                    if df is not None:
                        gridlog_df = pd.concat([gridlog_df, df], ignore_index=True)

            if not gridlog_df.empty:
                merged_for_compile = merge_wrapped_gridlog_rows(gridlog_df)
                f3 = f"Compiled_Gridlog_{folder_date}.xlsx"
                merged_for_compile.to_excel(f3, index=False)
                print("✅ Saved merged Gridlog:", f3)

                 # ---------- 4th OUTPUT — Categorized Gridlog (LOCAL ONLY) ----------
        # Use the already merged gridlog (if present), otherwise fall back and merge now
        if not gridlog_df.empty:
            merged_for_category = merged_for_compile if not merged_for_compile.empty else merge_wrapped_gridlog_rows(gridlog_df)

            # Normalize column names to expected keys for categorization
            message_col = find_col(merged_for_category, ["message", "Message", "Log Message", "logmessage"]) or "message"
            logtype_col = find_col(merged_for_category, ["log_type", "Log Type", "Type", "logtype"]) or "log_type"

            work = merged_for_category.copy()
            if message_col not in work.columns:
                work["message"] = ""
            else:
                work = work.rename(columns={message_col: "message"})
            if logtype_col not in work.columns:
                work["log_type"] = ""
            else:
                work = work.rename(columns={logtype_col: "log_type"})

           # Add expiry context columns (EXACT AS USER INPUT)
            exact_index = extract_index_exact(original_expiry_text).upper()
            exact_dte   = extract_dte_exact(original_expiry_text).upper()

            work["index"] = exact_index
            work["dte"]   = exact_dte

            print("⏳ Categorizing compiled Gridlog...")
            work["category"] = work.apply(lambda r: categorize_message(r), axis=1)

            # --- Validation: Check uncategorized ERROR / WARNING / ATTENTION ---
            critical_types = ["ERROR", "WARNING", "ATTENTION"]

            check_df = work[
                work["log_type"].str.upper().isin(critical_types)
            ]

            uncategorized = check_df[
                check_df["category"].isna() | (check_df["category"].astype(str).str.strip() == "")
            ]

            if not uncategorized.empty:
                print("⚠️ Uncategorized critical log types found:")

                counts = (
                    uncategorized["log_type"]
                    .str.upper()
                    .value_counts()
                    .to_dict()
                )

                for k, v in counts.items():
                    print(f"   🔸 {k}: {v} row(s) uncategorized")
            else:
                print("✅ All ERROR, WARNING, and ATTENTION rows are categorized")

            f4 = f"Compiled_Gridlog_Categorized_{folder_date}.xlsx"

            with pd.ExcelWriter(
                f4,
                engine="xlsxwriter",
                datetime_format="dd-mm-yyyy"   # ⭐ THIS IS THE KEY
            ) as writer:
                work.to_excel(writer, index=False, sheet_name="Sheet1")
                
            # ---------- ORDERBOOK ----------
        orderbook_df = pd.DataFrame()
        if 'orderbook' in folder_map:
            ob_id = folder_map['orderbook']
            ob_files = drive.ListFile({'q': f"'{ob_id}' in parents and trashed=false"}).GetList() if folder_mode == "drive" else list_local_folder(ob_id)

            for f in ob_files:
                if f['title'].endswith('.csv'):
                    f_path = fetch_file(f, temp_dir, folder_mode)
                    df = process_orderbook_csv(f_path, f['title'])
                    if df is not None:
                        orderbook_df = pd.concat([orderbook_df, df], ignore_index=True)

            if not orderbook_df.empty:
                int_cols = ['SNO', 'Order ID', 'Quantity']
                for col in int_cols:
                    if col in orderbook_df.columns:
                        orderbook_df[col] = pd.to_numeric(orderbook_df[col], errors='coerce').fillna(0).astype(int)

                float_cols = ['Price', 'Avg Price', 'Trigger Price']
                for col in float_cols:
                    if col in orderbook_df.columns:
                        orderbook_df[col] = pd.to_numeric(orderbook_df[col], errors='coerce').fillna(0.0).round(2)

                orderbook_df["Date"] = folder_date

                f2 = f"Compiled_Orderbook_{folder_date}.csv"
                orderbook_df.to_csv(f2, index=False)
                print("✅ Saved", f2)

            print("✅ Saved 4th file:", f4)

    print("\n✅ Script complete. All Excel files saved locally (no SQL updates, no unmatched log file).")

if __name__ == "__main__":
    main()
