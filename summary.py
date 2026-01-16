import pandas as pd
from datetime import datetime
from file_utils import clean_header
from config import STANDARD_HEADER
import re

def extract_mtm(remark):
    if pd.isna(remark):
        return 0
    match = re.search(r'=\s*([-+]?\d*\.?\d+)|\s+([-+]?\d*\.?\d+)', str(remark))
    if match:
        return float(match.group(1) or match.group(2))
    return 0

def process_summary_excel(file_path, filename, folder_date):
    try:
        if filename.startswith("~$"):
            return None, None, None, False
        
        users_df = pd.read_excel(file_path, sheet_name="Users", engine="openpyxl", dtype=str)
        users_df.columns = clean_header(users_df.columns)
        users_df.columns = STANDARD_HEADER[:len(users_df.columns)]
        expected_server = filename.split(" ")[0].strip()
        mismatch = not users_df['SERVER'].str.strip().eq(expected_server).all()

        users_df = users_df[~users_df['Alias'].str.contains("deal", case=False, na=False)]
        users_df = users_df[users_df['Broker'].str.strip().ne("APITest")]

        users_df['Realized P&L'] = pd.to_numeric(users_df['Realized P&L'], errors='coerce')
        users_df = users_df[users_df['Realized P&L'] != 0].dropna(subset=['Realized P&L'])

        int_cols = ['SNO', 'ALLOCATION', 'Qty Multiplier', 'MAX LOSS', 'Available Margin',
                    'ALGO', 'Total Orders', 'Total Lots']
        for col in int_cols:
            users_df[col] = pd.to_numeric(users_df[col], errors='coerce').fillna(0).astype(int)

        users_df['Date'] = folder_date
        try:
            date_obj = datetime.strptime(folder_date, "%d-%m-%Y")
            users_df["Month"] = date_obj.strftime("%b-%y")
            users_df["Day"] = date_obj.strftime("%A")
        except:
            users_df["Month"], users_df["Day"] = "Invalid", "Invalid"

        server = filename.split('_')[0].split(' ')[0]

        # MultiLeg Orders sheet (if present)
        try:
            multileg_df = pd.read_excel(file_path, sheet_name="MultiLeg Orders", engine="openpyxl", dtype=str)
            multileg_df = multileg_df.dropna(how="all")
            multileg_df = multileg_df[~multileg_df.apply(lambda r: r.astype(str).str.strip().eq("").all(), axis=1)]
            multileg_df["Server"] = server
            multileg_df['Date'] = folder_date
        except Exception:
            multileg_df = None

        int_cols_multileg = ['SNO', 'Leg ID', 'Quantity', 'Filled Quantity']
        for col in int_cols_multileg:
            multileg_df[col] = pd.to_numeric(multileg_df[col], errors='coerce').fillna(0).astype(int)

        # Legs sheet (if present)
        try:
            legs_df = pd.read_excel(file_path, sheet_name="Legs", engine="openpyxl", dtype=str)
            legs_df = legs_df.dropna(how="all")
            legs_df = legs_df[~legs_df.apply(lambda r: r.astype(str).str.strip().eq("").all(), axis=1)]
            legs_df['Server'] = server
            legs_df['Date'] = folder_date
        except Exception:
            legs_df = None

        int_cols_leg = ['SNO', 'Leg SNO', 'Leg ID', 'Lots', 'Entry Qty', 'Entry Filled Qty', 'Exit Qty' ,'Exit Filled Qty', 'Total Lots', 'Total Orders']
        for col in int_cols_leg:
            legs_df[col] = pd.to_numeric(legs_df[col], errors='coerce').fillna(0).astype(int)

        return users_df, multileg_df, legs_df, mismatch

    except Exception as e:
        print(f"❌ Error in Summary file {filename}: {e}")
        return None, None, None, False

def fill_sl_from_running_users(sheet1_df: pd.DataFrame, ru_csv_path: str) -> pd.DataFrame:
    ru = pd.read_csv(ru_csv_path, dtype=str, header=0)
    if ru.shape[1] < 10:
        raise ValueError(f"Running-users file has {ru.shape[1]} columns; need at least 10 (A..J).")

    key = ru.iloc[:, 0].astype(str).str.strip()   # Column A: UserID
    val = ru.iloc[:, 9]                           # Column J
    vmap = dict(zip(key, val))

    mapped = sheet1_df["UserID"].astype(str).str.strip().map(vmap)
    upper = mapped.astype(str).str.strip().str.upper()
    na_like = mapped.isna() | upper.isin({"N/A", "#N/A"}) | (upper.eq(""))

    nums = pd.to_numeric(mapped, errors="coerce")
    is_zero = (~na_like) & nums.eq(0)

    indicator = pd.Series("NA", index=sheet1_df.index, dtype=object)
    indicator[is_zero] = 0
    indicator[(~na_like) & (~is_zero)] = 1

    sheet1_df["SL HIT/NOT"] = indicator
    return sheet1_df