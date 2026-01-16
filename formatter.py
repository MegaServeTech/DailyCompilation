import os
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, Border, Side, PatternFill
from openpyxl.utils import get_column_letter

def apply_format_to_sheet2(file_path, sheet_name="Sheet2", save_as_new=True):
    header_fill = PatternFill("solid", fgColor="4F81BD")
    header_font = Font(bold=True, color="FFFFFF")
    grand_total_fill = PatternFill("solid", fgColor="D1C9E1")
    palette = ["F1DCDB", "ECF0DF", "F3DBDB", "DBEEF4", "FEE9D8", "B8CCE4", "FFC8CE", "F0DCDD", "ECF0E1"]

    thin_border = Border(
        left=Side(style='thin'), right=Side(style='thin'),
        top=Side(style='thin'),  bottom=Side(style='thin')
    )
    bold_font = Font(bold=True)
    center_align = Alignment(horizontal="center", vertical="center")

    def norm(v):
        return (str(v).strip().lower()) if v is not None else ""

    def is_row_empty(ws, row_idx, max_col):
        for c in range(1, max_col + 1):
            if ws.cell(row=row_idx, column=c).value not in (None, ""):
                return False
        return True

    wb = load_workbook(file_path)
    ws = wb[sheet_name] if sheet_name and sheet_name in wb.sheetnames else wb.worksheets[1]
    last_col = ws.max_column

    # Step 1: insert blank after each "Sub-Total"
    sub_rows = []
    for r in range(1, ws.max_row + 1):
        v = ws.cell(row=r, column=1).value
        if isinstance(v, str) and v.strip().lower() == "sub-total":
            sub_rows.append(r)
    for r in reversed(sub_rows):
        after = r + 1
        if after <= ws.max_row and is_row_empty(ws, after, last_col):
            continue
        ws.insert_rows(after, amount=1)

    last_col = ws.max_column
    max_row  = ws.max_row

    # Step 2: header detection
    header_row = None
    for r in range(1, min(15, max_row) + 1):
        vals = [str(ws.cell(r, c).value).strip().upper() if ws.cell(r, c).value is not None else ""
                for c in range(1, last_col + 1)]
        if "ALGO" in vals and "SERVER" in vals:
            header_row = r
            break
    if header_row is None:
        raise RuntimeError("Couldn't detect header row (looking for 'ALGO' and 'SERVER').")

    # Style header
    for c in range(1, last_col + 1):
        cell = ws.cell(header_row, c)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = center_align
        cell.border = thin_border

    ws.freeze_panes = f"A{header_row+1}"

    # Locate sections and grand total
    data_start = header_row + 1
    sub_rows_after = []
    grand_row = None

    r = data_start
    while r <= ws.max_row:
        v = norm(ws.cell(r, 1).value)
        if v == "grand total":
            grand_row = r
            break
        if v == "sub-total":
            sub_rows_after.append(r)
        r += 1

    sections = []
    start = data_start
    for s in sub_rows_after:
        sections.append((start, s))
        next_row = s + 1
        if next_row <= ws.max_row and is_row_empty(ws, next_row, last_col):
            start = next_row + 1
        else:
            start = next_row

    for i, (rs, rend) in enumerate(sections):
        fill = PatternFill("solid", fgColor=palette[i % len(palette)])
        for rr in range(rs, rend + 1):
            for cc in range(1, last_col + 1):
                cell = ws.cell(rr, cc)
                cell.fill = fill
                cell.border = thin_border

    for _, subtotal_r in sections:
        for c in range(1, last_col + 1):
            ws.cell(subtotal_r, c).font = bold_font

    if grand_row:
        for c in range(1, last_col + 1):
            cell = ws.cell(grand_row, c)
            cell.font = bold_font
            cell.fill = grand_total_fill
            cell.border = Border(
                left=Side(style='thin'), right=Side(style='thin'),
                top=Side(style='thin'),  bottom=Side(style='thin')
            )

    # Step 3: center + auto-fit; round numbers; 2 decimals for Return %
    merged_blank_rows = set()
    for rng in ws.merged_cells.ranges:
        if getattr(rng, "min_row", None) is not None and rng.min_row == rng.max_row:
            row_idx = rng.min_row
            if ws.cell(row=row_idx, column=1).value in (None, ""):
                merged_blank_rows.add(row_idx)

    return_col = None
    for c in range(1, last_col + 1):
        hdr = str(ws.cell(header_row, c).value).strip().upper()
        if hdr == "RETURN %":
            return_col = c
            break

    for r in range(1, ws.max_row + 1):
        if r in merged_blank_rows:
            ws.cell(r, 1).alignment = center_align
            continue
        for c in range(1, last_col + 1):
            cell = ws.cell(r, c)
            val = cell.value
            if isinstance(val, (int, float)):
                if c == return_col:
                    cell.value = round(float(val), 2)
                    cell.number_format = '0.00'
                else:
                    val = round(val)
                    cell.value = val
                    cell.number_format = '#,##,##0'   # Indian format
            cell.alignment = center_align
            cell.border = thin_border

    # Auto-fit column widths
    for c in range(1, ws.max_column + 1):
        max_len = 0
        for r in range(1, ws.max_row + 1):
            val = ws.cell(r, c).value
            if val is None:
                continue
            length = len(str(val))
            if ws.cell(r, c).font and ws.cell(r, c).font.bold:
                length += 1
            if length > max_len:
                max_len = length
        ws.column_dimensions[get_column_letter(c)].width = min(max_len + 2, 20)

    if save_as_new:
        base, ext = os.path.splitext(file_path)
        out_path = f"{base}_blanks_colored_centered{ext}"
    else:
        out_path = file_path

    wb.save(out_path)
    print(f"✅ Sheet2 formatted and saved to: {out_path}")
    return out_path