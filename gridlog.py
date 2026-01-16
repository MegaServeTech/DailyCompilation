import pandas as pd
from file_utils import clean_header, find_col
from itertools import groupby
from operator import itemgetter

def process_gridlog_csv(file_path, filename, folder_date):
    try:
        df = pd.read_csv(file_path, dtype=str)
        df.columns = clean_header(df.columns)
        server = filename.split('_')[0].split(' ')[0]
        df['Server'] = server
        df['Date'] = folder_date
        df['Date'] = pd.to_datetime(
            df['Date'],
            format='%d-%m-%Y',
            errors='coerce'
        )
 
        return df
    except Exception as e:
        print(f"❌ Error in Grid Log file {filename}: {e}")
        return None

def merge_wrapped_gridlog_rows(df: pd.DataFrame) -> pd.DataFrame:
    """
    Implements your logic:
      - Identify rows where 'Timestamp' is NOT in HH:MM:SS:MS (non-time-only).
      - Group consecutive such rows; for each index in those groups:
          * Append that row's Timestamp to the previous row's Message.
          * Copy current row's Log Type -> previous row's UserID
          * Copy current row's Message -> previous row's Strategy Tag
          * Copy current row's UserID -> previous row's Option Portfolio
      - Drop these 'non-time' rows.
    Works even if column names vary slightly (e.g., ' Option Portfolio').
    """
    if df is None or df.empty:
        return df.copy()

    # Identify columns
    tcol = find_col(df, ["Timestamp", "Time", "Time Stamp", "Log Time", "timestamp"])
    mcol = find_col(df, ["Message", "Log Message", "Details", "message"])
    lcol = find_col(df, ["Log Type", "Type", "Level", "log_type"])
    ucol = find_col(df, ["UserID", "User Id", "User ID", "userid", "user id"])
    scol = find_col(df, ["Strategy Tag", "StrategyTag", "Tag", "strategy tag"])
    pcol = find_col(df, ["Option Portfolio", " Option Portfolio", "OptionPortfolio"])

    # If we don't have Timestamp or Message, nothing to do
    if not tcol or not mcol:
        return df.copy()

    work = df.copy()
    ts = work[tcol].astype(str).str.strip()
    time_only_mask = ts.str.match(r'^\d{2}:\d{2}:\d{2}:\d{3}$', na=False)
    non_time_idx_labels = work.index[~time_only_mask].tolist()

    # Sort by actual position (RangeIndex assumed, but handle generic index)
    if not isinstance(work.index, pd.RangeIndex):
        pos_map = {lbl: pos for pos, lbl in enumerate(work.index)}
        non_time_positions = sorted(pos_map[i] for i in non_time_idx_labels)
    else:
        non_time_positions = sorted(non_time_idx_labels)

    # Group consecutive positions
    continuous_groups = []
    non_continuous = []
    for k, g in groupby(enumerate(non_time_positions), lambda x: x[1] - x[0]):
        group = list(map(itemgetter(1), g))
        if len(group) > 1:
            continuous_groups.append(group)
        else:
            non_continuous.extend(group)

    def label_at_pos(pos):
        if isinstance(work.index, pd.RangeIndex):
            return pos
        return work.index[pos]

    def set_cell(row_pos, col_name, value):
        if col_name:
            lbl = label_at_pos(row_pos)
            work.at[lbl, col_name] = value

    # Logic A: continuous groups
    for group in continuous_groups:
        prev_pos = group[0] - 1
        if prev_pos < 0:
            continue
        prev_lbl = label_at_pos(prev_pos)
        for pos in group:
            cur_lbl = label_at_pos(pos)
            prev_msg = str(work.at[prev_lbl, mcol]) if pd.notna(work.at[prev_lbl, mcol]) else ""
            cur_ts = str(work.at[cur_lbl, tcol]) if pd.notna(work.at[cur_lbl, tcol]) else ""
            set_cell(prev_pos, mcol, (prev_msg + " " + cur_ts).strip())

            if ucol and lcol:
                set_cell(prev_pos, ucol, work.at[cur_lbl, lcol])
            if scol and mcol:
                set_cell(prev_pos, scol, work.at[cur_lbl, mcol])
            if pcol and ucol:
                set_cell(prev_pos, pcol, work.at[cur_lbl, ucol])

    # Logic B: non-continuous singletons
    for pos in non_continuous:
        prev_pos = pos - 1
        if prev_pos < 0:
            continue
        prev_lbl = label_at_pos(prev_pos)
        cur_lbl = label_at_pos(pos)
        prev_msg = str(work.at[prev_lbl, mcol]) if pd.notna(work.at[prev_lbl, mcol]) else ""
        cur_ts = str(work.at[cur_lbl, tcol]) if pd.notna(work.at[cur_lbl, tcol]) else ""
        set_cell(prev_pos, mcol, (prev_msg + " " + cur_ts).strip())
        if ucol and lcol:
            set_cell(prev_pos, ucol, work.at[cur_lbl, lcol])
        if scol and mcol:
            set_cell(prev_pos, scol, work.at[cur_lbl, mcol])
        if pcol and ucol:
            set_cell(prev_pos, pcol, work.at[cur_lbl, ucol])

    # Drop all non-time rows
    to_drop_labels = [label_at_pos(p) for p in non_time_positions]
    work = work.drop(index=to_drop_labels, errors="ignore")
    return work