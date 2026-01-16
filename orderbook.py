import pandas as pd
from file_utils import clean_header

def process_orderbook_csv(file_path, filename):
    try:
        headers_df = pd.read_csv(file_path, nrows=0, dtype=str)
        headers = clean_header(headers_df.columns)

        if len(headers) not in [19, 20]:
            return None

        if len(headers) == 20:
            headers = headers[:19] + ["Tag"]
        else:
            headers.append("Tag")

        df = pd.read_csv(file_path, header=None, skiprows=1, dtype=str)
        if len(df.columns) != 20:
            return None

        df.columns = headers
        if "Tag" in df.columns:
            df["Tag"] = df["Tag"].astype(str).str.strip()

        server_name = filename.split('_')[0].split(' ')[0]
        df['Server'] = server_name
        return df
    except Exception as e:
        print(f"❌ Error in {filename}: {e}")
        return None