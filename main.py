import os, shutil
import tempfile
from datetime import datetime
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font

from auth_utils import authenticate_drive, extract_folder_id
from file_utils import parse_expiry_context, find_col, parse_date_string, choose_local_folder, list_local_folder, fetch_file
from orderbook import process_orderbook_csv
from gridlog import process_gridlog_csv, merge_wrapped_gridlog_rows
from summary import process_summary_excel, extract_mtm, fill_sl_from_running_users
from formatter import apply_format_to_sheet2
from categorizer import categorize_message

from file_utils import choose_local_folder, list_local_folder  # ← add this import

def main():

    print("\n📂 Select data source:")
    print("1️⃣  Google Drive")
    print("2️⃣  Local Folder")
    choice = input("Enter choice (1 or 2): ").strip()

    drive = None
    folder_id = None
    folder_path = None

    # --------------------------------------------------------
    # OPTION 1 → GOOGLE DRIVE  (your existing behavior)
    # --------------------------------------------------------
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

    # --------------------------------------------------------
    # OPTION 2 → LOCAL FOLDER  (NEW FEATURE)
    # --------------------------------------------------------
    elif choice == "2":
        folder_path = choose_local_folder()     # pops up folder dialog
        folder_name = os.path.basename(folder_path)

        # mimic Google Drive file-listing structure
        all_files = list_local_folder(folder_path)

        folder_mode = "local"

    else:
        print("❌ Invalid selection. Choose 1 or 2.")
        return

    # Expiry context → used for categorized gridlog extra cols
    expiry_ctx = input("🔢🗓️  Enter INDEX & EXPIRY value for the files (e.g., 'NIFTY 0DTE' or 'SENSEX 1DTE'): ").strip()
    parsed_index, parsed_dte = parse_expiry_context(expiry_ctx)

    if folder_mode == "drive":
        main_folder = drive.CreateFile({'id': folder_id})
        main_folder.FetchMetadata()
        folder_name = main_folder['title']
    else:
        # Local folder → its name is just the folder's basename
        folder_name = os.path.basename(folder_path)
    folder_date = parse_date_string(folder_name)
    if folder_date == "Unknown":
        print(f"⚠ Could not parse date from folder name: '{folder_name}'")
        folder_date = input("📅 Enter fallback date (DD-MM-YYYY): ").strip()


    print(f"📅 Using folder date: {folder_date}")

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
            if folder_mode == "drive":
                sm_files = drive.ListFile({'q': f"'{sm_id}' in parents and trashed=false"}).GetList()
            else:
                sm_files = list_local_folder(sm_id)
            for f in sm_files:
                if f['title'].endswith(('.xlsx', '.xls')):
                    f_path = os.path.join(temp_dir, f['title'])
                    if folder_mode == "drive":
                        f.GetContentFile(f_path)
                    else:
                        # LOCAL — simply copy local file path
                        local_source = f['id']            # contains full path
                        shutil.copy(local_source, f_path)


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
            summary_df["INDEX"] = f"{parsed_index} {parsed_dte}"
            summary_df.drop(columns=["P&L %"], errors="ignore", inplace=True)
            index_pos = summary_df.columns.get_loc("INDEX")
            summary_df.insert(index_pos, "Sq off Time", "")

            summary_df["MTM"] = summary_df["Realized P&L"]
            mask_algo = summary_df["ALGO"].isin([8, 19])
            summary_df.loc[mask_algo, "MTM"] = summary_df.loc[mask_algo, "REMARK"].apply(extract_mtm)
            summary_df["Unrealized P&L"] = summary_df["MTM"] - summary_df["Realized P&L"]
            summary_df.loc[summary_df["MTM"] == 0, "Unrealized P&L"] = 0

            ru_path = "running-users.csv"
            try:
                if os.path.isfile(ru_path):
                    summary_df = fill_sl_from_running_users(summary_df, ru_path)
                else:
                    summary_df["SL HIT/NOT"] = "NA"
            except Exception as e:
                print(f"⚠ SL HIT/NOT fill failed: {e}")
                if "SL HIT/NOT" not in summary_df.columns:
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
                    "MTM" : "sum",
                }).rename(columns={
                    "UserID": "No. of Users",
                    "SL HIT/NOT": "No. of SL Hit Users",
                }).reset_index()
            )
            grouped["Return %"] = (
                grouped["Realized P&L"] / grouped["ALLOCATION"]
            ).replace([float('inf'), -float('inf')], 0).fillna(0).round(2)

            final_summary = pd.DataFrame()
            for algo in grouped["ALGO"].unique():
                section = grouped[grouped["ALGO"] == algo].copy()
                subtotal = section.drop(columns=["ALGO", "SERVER", "Return %"], errors="ignore").sum(numeric_only=True)
                server_count = section["SERVER"].nunique()
                subtotal["ALGO"] = "Sub-Total"
                subtotal["SERVER"] = int(server_count)
                subtotal["Return %"] = round(
                    (subtotal.get("Realized P&L", 0) / subtotal.get("ALLOCATION", 0))
                    if subtotal.get("ALLOCATION", 0) else 0, 2
                )
                final_summary = pd.concat([final_summary, section, pd.DataFrame([subtotal])], ignore_index=True)

            subtotal_rows = final_summary[final_summary["ALGO"] == "Sub-Total"].copy()
            gt = subtotal_rows.drop(columns=["ALGO", "SERVER", "Return %"], errors="ignore").sum(numeric_only=True)
            gt["ALGO"] = "Grand Total"
            gt["SERVER"] = int(subtotal_rows["SERVER"].astype(int).sum())
            gt["Return %"] = round(
                (gt.get("Realized P&L", 0) / gt.get("ALLOCATION", 0))
                if gt.get("ALLOCATION", 0) else 0, 2
            )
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
            cell = ws.cell(row=1, column=1)
            cell.value = title
            cell.font = Font(size=11, bold=True, italic=True, underline='single')
            cell.alignment = Alignment(horizontal="center")
            wb.save(f1)
            print("✅ Saved", f1)

            apply_format_to_sheet2(f1, sheet_name="Sheet2", save_as_new=False)

            if mismatches:
                print("\n⚠ SERVER mismatches found in:")
                for f in mismatches:
                    print(f" - {f}")
            else:
                print("✔ All SERVER values match.")

            if not multileg_df.empty:
                f5 = f"Compiled_Multileg_Orders_{folder_date}.xlsx"
                multileg_df.to_excel(f5, index=False, engine = "openpyxl")
                print("✅ Saved", f5)

            if not legs_df.empty:
                f6 = f"Compiled_Legs_{folder_date}.xlsx"
                legs_df.to_excel(f6, index=False, engine = "openpyxl")
                print("✅ Saved", f6)

        # ---------- ORDERBOOK ----------
        orderbook_df = pd.DataFrame()
        if 'orderbook' in folder_map:
            ob_id = folder_map['orderbook']
            if folder_mode == "drive":
                ob_files = drive.ListFile({'q': f"'{ob_id}' in parents and trashed=false"}).GetList()
            else:
                ob_files = list_local_folder(ob_id)
            for f in ob_files:
                if f['title'].endswith('.csv'):
                    f_path = fetch_file(f, temp_dir, folder_mode)
                    df = process_orderbook_csv(f_path, f['title'])
                    if df is not None:
                        orderbook_df = pd.concat([orderbook_df, df], ignore_index=True)

            if not orderbook_df.empty:
               # integers
                int_cols = ['SNO', 'Order ID', 'Quantity']
                for col in int_cols:
                    if col in orderbook_df.columns:
                        orderbook_df[col] = pd.to_numeric(orderbook_df[col], errors='coerce').fillna(0).astype(int)

                # floats (2 decimals)
                float_cols = ['Price', 'Avg Price', 'Trigger Price']
                for col in float_cols:
                    if col in orderbook_df.columns:
                        orderbook_df[col] = (
                            pd.to_numeric(orderbook_df[col], errors='coerce')
                            .fillna(0.0)
                            .round(2)                 # e.g., 1.69451654 -> 1.69
                            .astype(float)
                        )

                if "Tag" in orderbook_df.columns:
                    orderbook_df["Tag"] = orderbook_df["Tag"].astype(str).str.strip()
                f2 = f"Compiled_Orderbook_{folder_date}.csv"
                orderbook_df["Date"] = folder_date
                orderbook_df["Order ID"] = orderbook_df["Order ID"].astype(str)
                orderbook_df["Exchg Order ID"] = orderbook_df["Exchg Order ID"].astype(str)
                orderbook_df.to_csv(f2, index=False)
                print("✅ Saved", f2)

        # ---------- GRID LOG ----------
        gridlog_df = pd.DataFrame()
        if 'gridlog' in folder_map:
            gl_id = folder_map['gridlog']
            if folder_mode == "drive":
                gl_files = drive.ListFile({'q': f"'{gl_id}' in parents and trashed=false"}).GetList()
            else:
                gl_files = list_local_folder(gl_id)
            for f in gl_files:
                if f['title'].endswith('.csv'):
                    f_path = fetch_file(f, temp_dir, folder_mode)
                    df = process_gridlog_csv(f_path, f['title'], folder_date)
                    if df is not None:
                        gridlog_df = pd.concat([gridlog_df, df], ignore_index=True)

            if not gridlog_df.empty:
                # >>> NEW: apply merge logic to the compiled Gridlog as well <<<
                merged_for_compile = merge_wrapped_gridlog_rows(gridlog_df)

                f3 = f"Compiled_Gridlog_{folder_date}.xlsx"
                merged_for_compile.to_excel(f3, index=False, engine="openpyxl")
                print("✅ Saved (merged) compiled Gridlog:", f3)
        else:
            merged_for_compile = pd.DataFrame()  # ensure var exists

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

            # Add expiry context columns
            work["index"] = parsed_index
            work["dte"] = parsed_dte

            print("⏳ Categorizing compiled Gridlog...")
            work["category"] = work.apply(lambda r: categorize_message(r), axis=1)

            f4 = f"Compiled_Gridlog_Categorized_{folder_date}.xlsx"
            work.to_excel(f4, index=False, engine="openpyxl")
            print("✅ Saved 4th file:", f4)

    print("\n✅ Script complete. All Excel files saved locally (no SQL updates, no unmatched log file).")

if __name__ == "__main__":
    main()