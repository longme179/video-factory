from __future__ import annotations

"""Generate the sellable Excel / Google Sheets companion workbook with 100% live formulas."""

from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

OUT_XLSX = Path(__file__).resolve().parent / "Wealth_Machine_Simulator_Pro.xlsx"


def build_workbook() -> Path:
    wb = Workbook()

    # Palette (Obsidian Swiss Vault executive dark-header + clean printable cells)
    bg_dark = PatternFill("solid", fgColor="0B0D11")
    bg_panel = PatternFill("solid", fgColor="161B26")
    bg_input = PatternFill("solid", fgColor="FFF8E1")
    bg_stripe = PatternFill("solid", fgColor="F7F8FA")
    thin_border = Border(
        left=Side(style="thin", color="D4AF37"),
        right=Side(style="thin", color="D4AF37"),
        top=Side(style="thin", color="D4AF37"),
        bottom=Side(style="thin", color="D4AF37"),
    )

    # =========================================================================
    # TAB 1: WEALTH MACHINE SIMULATOR (Cash vs Compounding, 40-Year Live Ledger)
    # =========================================================================
    ws = wb.active
    ws.title = "Wealth Simulator"
    ws.views.sheetView[0].showGridLines = True

    ws.merge_cells("A1:F1")
    ws["A1"] = "OBSIDIAN SWISS VAULT — WEALTH MACHINE SIMULATOR PRO"
    ws["A1"].font = Font(name="Calibri", size=16, bold=True, color="F2D27A")
    ws["A1"].fill = bg_dark
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 34

    # Inputs block (B3:B6) — clearly highlighted editable yellow-gold inputs
    inputs = [
        ("Starting Principal ($)", 10000, "$#,##0"),
        ("Monthly Contribution ($)", 0, "$#,##0"),
        ("Expected Annual Return (%)", 0.08, "0.0%"),
        ("Annual Inflation Rate (%)", 0.032, "0.0%"),
    ]
    for idx, (label, val, num_fmt) in enumerate(inputs, start=3):
        ws[f"A{idx}"] = label
        ws[f"A{idx}"].font = Font(bold=True, color="14161A")
        ws[f"B{idx}"] = val
        ws[f"B{idx}"].number_format = num_fmt
        ws[f"B{idx}"].fill = bg_input
        ws[f"B{idx}"].border = thin_border
        ws[f"B{idx}"].font = Font(bold=True, color="0B0D11")

    # Summary KPI block (D3:E6) — 100% live formulas pointing to Year 30 (Row 40)!
    kpis = [
        ("Year 30 Cash Real Power", "=C40", "$#,##0", "C0392B"),
        ("Year 30 Turbine Nominal", "=D40", "$#,##0", "138D5B"),
        ("Year 30 Turbine Real Power", "=E40", "$#,##0", "138D5B"),
        ("Real Wealth Multiplier (Yr 30)", "=E40/C40", '0.0"×"', "B8860B"),
    ]
    for idx, (label, formula, num_fmt, hex_col) in enumerate(kpis, start=3):
        ws[f"D{idx}"] = label
        ws[f"D{idx}"].font = Font(bold=True, color="F2D27A")
        ws[f"D{idx}"].fill = bg_panel
        ws[f"E{idx}"] = formula
        ws[f"E{idx}"].number_format = num_fmt
        ws[f"E{idx}"].font = Font(bold=True, size=12, color=hex_col)
        ws[f"E{idx}"].border = thin_border

    # Table headers on Row 9
    headers = [
        "Year",
        "Total Deposited",
        "Cash Real Power",
        "Compound Nominal",
        "Compound Real Power",
        "Real Wealth Gap ($)",
    ]
    for col_i, h in enumerate(headers, start=1):
        cell = ws.cell(row=9, column=col_i, value=h)
        cell.font = Font(bold=True, color="F2D27A")
        cell.fill = bg_dark
        cell.alignment = Alignment(horizontal="center")
    ws.row_dimensions[9].height = 24

    # Rows 10..50 = Year 0 .. Year 40 (Row 40 = Year 30!)
    for yr in range(0, 41):
        r = 10 + yr
        ws.cell(row=r, column=1, value=yr)
        if yr == 0:
            ws.cell(row=r, column=2, value="=$B$3")
            ws.cell(row=r, column=3, value="=$B$3")
            ws.cell(row=r, column=4, value="=$B$3")
        else:
            prev = r - 1
            ws.cell(row=r, column=2, value=f"=B{prev}+$B$4*12")
            ws.cell(row=r, column=3, value=f"=B{r}/((1+$B$6)^A{r})")
            ws.cell(row=r, column=4, value=f"=D{prev}*(1+$B$5)+$B$4*12")
        ws.cell(row=r, column=5, value=f"=D{r}/((1+$B$6)^A{r})")
        ws.cell(row=r, column=6, value=f"=E{r}-C{r}")

        for c in range(2, 7):
            cell = ws.cell(row=r, column=c)
            cell.number_format = "$#,##0"
            if yr % 2 == 1:
                cell.fill = bg_stripe

    widths = [12, 20, 20, 22, 22, 22]
    for idx, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(idx)].width = w

    # =========================================================================
    # TAB 2: COST OF WAITING 10 YEARS (Age 22 vs Age 32 Paradox)
    # =========================================================================
    ws2 = wb.create_sheet("Cost of Waiting 10Y")
    ws2.merge_cells("A1:E1")
    ws2["A1"] = "THE 10-YEAR DELAY PARADOX — START TODAY VS WAIT 10 YEARS"
    ws2["A1"].font = Font(name="Calibri", size=14, bold=True, color="F2D27A")
    ws2["A1"].fill = bg_dark
    ws2["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws2.row_dimensions[1].height = 30

    ws2["A3"] = "Monthly Deposit ($)"
    ws2["B3"] = 300
    ws2["B3"].number_format = "$#,##0"
    ws2["B3"].fill = bg_input
    ws2["A4"] = "Annual Return (%)"
    ws2["B4"] = 0.08
    ws2["B4"].number_format = "0.0%"
    ws2["B4"].fill = bg_input
    ws2["D3"] = "Cost of Waiting (Yr 35)"
    ws2["D3"].font = Font(bold=True, color="C0392B")
    ws2["E3"] = "=C43-D43"
    ws2["E3"].number_format = "$#,##0"
    ws2["E3"].font = Font(bold=True, size=12, color="C0392B")

    h2 = ["Year", "Age (from 22)", "Start Today ($)", "Wait 10 Years ($)", "Wealth Lost ($)"]
    for col_i, h in enumerate(h2, start=1):
        cell = ws2.cell(row=7, column=col_i, value=h)
        cell.font = Font(bold=True, color="F2D27A")
        cell.fill = bg_dark
        cell.alignment = Alignment(horizontal="center")

    for yr in range(0, 41):
        r = 8 + yr
        ws2.cell(row=r, column=1, value=yr)
        ws2.cell(row=r, column=2, value=f"=22+A{r}")
        if yr == 0:
            ws2.cell(row=r, column=3, value=0)
            ws2.cell(row=r, column=4, value=0)
        else:
            prev = r - 1
            ws2.cell(row=r, column=3, value=f"=C{prev}*(1+$B$4)+$B$3*12")
            ws2.cell(row=r, column=4, value=f"=IF(A{r}<=10,0,D{prev}*(1+$B$4)+$B$3*12)")
        ws2.cell(row=r, column=5, value=f"=C{r}-D{r}")
        for c in (3, 4, 5):
            ws2.cell(row=r, column=c).number_format = "$#,##0"

    for idx, w in enumerate([10, 16, 20, 20, 20], start=1):
        ws2.column_dimensions[get_column_letter(idx)].width = w

    wb.save(str(OUT_XLSX))
    return OUT_XLSX


if __name__ == "__main__":
    p = build_workbook()
    print(f"Saved Excel/Sheets workbook -> {p}")
