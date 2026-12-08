"""Load the raw CSVs into SQLite, run the SQL and write the reports."""
import csv
import re
import sqlite3
from pathlib import Path

import matplotlib
import xlsxwriter

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"
BLUE, ORANGE, GREY = "#1F5FA8", "#E07B39", "#B8C2CC"


def load_raw(con):
    for path in sorted((ROOT / "data" / "raw").glob("*.csv")):
        with open(path, newline="", encoding="utf-8") as f:
            header, *rows = csv.reader(f)
        table = f"raw_{path.stem}"
        con.execute(f"DROP TABLE IF EXISTS {table}")
        con.execute(f"CREATE TABLE {table} ({', '.join(c + ' TEXT' for c in header)})")
        con.executemany(f"INSERT INTO {table} VALUES ({', '.join('?' * len(header))})", rows)


def check(con):
    """Stop if cleaning lost or invented data."""
    def one(sql):
        return con.execute(sql).fetchone()[0]

    assert one("SELECT COUNT(*) FROM orders") == one("SELECT COUNT(DISTINCT order_id) FROM raw_orders")
    assert one("SELECT COUNT(*) FROM v_sales") == one(
        "SELECT COUNT(*) FROM raw_order_items WHERE CAST(quantity AS INTEGER) > 0")
    assert one("SELECT COUNT(DISTINCT region) FROM customers") == 4
    assert one("SELECT COUNT(*) FROM orders WHERE order_date NOT LIKE '20__-__-__'") == 0
    assert not con.execute("PRAGMA foreign_key_check").fetchall()


def run_analysis(con):
    results = {}
    text = (ROOT / "sql" / "03_analysis.sql").read_text(encoding="utf-8")
    for name, sql in re.findall(r"-- name: (\w+)\n(.*?)(?=-- name: |\Z)", text, flags=re.S):
        cursor = con.execute(sql)
        results[name] = ([c[0] for c in cursor.description], cursor.fetchall())
    return results


def export_clean(con):
    """Flat file for Power BI."""
    out = ROOT / "data" / "clean"
    out.mkdir(parents=True, exist_ok=True)
    cursor = con.execute("SELECT * FROM v_sales ORDER BY order_id, product_name")
    with open(out / "sales_clean.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow([c[0] for c in cursor.description])
        writer.writerows(cursor)


def write_excel(results):
    book = xlsxwriter.Workbook(REPORTS / "sales_dashboard.xlsx")
    title = book.add_format({"bold": True, "font_size": 18, "font_color": BLUE})
    note = book.add_format({"italic": True, "font_color": "#666666"})
    label = book.add_format({"bold": True, "font_color": "white", "bg_color": BLUE, "align": "center"})
    head = book.add_format({"bold": True, "bottom": 1})
    money = book.add_format({"num_format": "#,##0"})
    percent = book.add_format({"num_format": "0.0%"})
    big = {f: book.add_format({"bold": True, "font_size": 16, "align": "center", "num_format": f})
           for f in ("#,##0", "0.0%")}

    dash = book.add_worksheet("Dashboard")
    dash.hide_gridlines(2)
    for name, (columns, rows) in results.items():
        sheet = book.add_worksheet(name)
        sheet.freeze_panes(1, 0)
        sheet.autofilter(0, 0, len(rows), len(columns) - 1)
        for c, column in enumerate(columns):
            is_percent = column in ("margin", "growth_vs_prev_month", "target_achieved", "revenue_share")
            style = percent if is_percent else None if column == "year" else money
            sheet.set_column(c, c, max(16, len(column) + 4), style)
            sheet.write(0, c, column, head)
            for r, row in enumerate(rows, 1):
                sheet.write(r, c, row[c])

    dash.set_column("A:A", 2)
    dash.set_column("B:M", 12)
    dash.write("B1", "Sales Performance Dashboard", title)
    dash.write("B2", "Sample data for a made-up company. Amounts in INR.", note)
    old, new = results["yearly_kpis"][1]
    cards = [("Revenue 2025", "=yearly_kpis!B3", new[1], "#,##0"),
             ("Growth vs 2024", "=yearly_kpis!B3/yearly_kpis!B2-1", new[1] / old[1] - 1, "0.0%"),
             ("Profit margin 2025", "=yearly_kpis!D3", new[3], "0.0%"),
             ("Orders 2025", "=yearly_kpis!E3", new[4], "#,##0"),
             ("Avg order value 2025", "=yearly_kpis!F3", new[5], "#,##0")]
    for n, (text, formula, value, fmt) in enumerate(cards):
        col = 1 + n * 2
        dash.merge_range(3, col, 3, col + 1, text, label)
        dash.merge_range(4, col, 4, col + 1, "", big[fmt])
        dash.write_formula(4, col, formula, big[fmt], value)

    def chart(kind, heading, cell, series, fmt="#,##0"):
        c = book.add_chart({"type": kind})
        for s in series:
            c.add_series(s)
        c.set_title({"name": heading, "name_font": {"size": 12}})
        c.set_y_axis({"num_format": fmt, "major_gridlines": {"visible": True, "line": {"color": "#E5E5E5"}}})
        c.set_legend({"position": "bottom"} if len(series) > 1 else {"none": True})
        c.set_size({"width": 470, "height": 280})
        dash.insert_chart(cell, c)

    def series(sheet, col, first, last, color, name=""):
        return {"name": name, "categories": [sheet, first, 0, last, 0], "values": [sheet, first, col, last, col],
                "fill": {"color": color}, "line": {"color": color}}

    millions = '0.0,,"M"'
    chart("line", "Monthly revenue", "B7",
          [series("monthly_revenue", 1, 1, 24, BLUE)], millions)
    chart("column", "2025 revenue against target", "H7",
          [series("region_vs_target", 2, 5, 8, BLUE, "Revenue"),
           series("region_vs_target", 3, 5, 8, GREY, "Target")], millions)
    chart("column", "Profit margin by category", "B22", [series("category_performance", 3, 1, 3, BLUE)], "0%")
    chart("column", "Profit margin by discount", "H22", [series("discount_impact", 3, 1, 3, ORANGE)], "0%")
    book.close()


def write_image(results):
    fig, ax = plt.subplots(2, 2, figsize=(13, 8))
    fig.suptitle("Sales performance, 2024 to 2025 (sample data, INR)", fontsize=16, fontweight="bold")

    rows = results["monthly_revenue"][1]
    ax[0, 0].plot([r[0] for r in rows], [r[1] / 1e6 for r in rows], color=BLUE, linewidth=2)
    ax[0, 0].set_xticks(range(0, 24, 3))
    ax[0, 0].set_ylim(bottom=0)
    ax[0, 0].set_title("Monthly revenue (millions)")

    rows = [r for r in results["region_vs_target"][1] if r[1] == 2025]
    spots = range(len(rows))
    ax[0, 1].bar([s - 0.2 for s in spots], [r[2] / 1e6 for r in rows], 0.4, color=BLUE, label="Revenue")
    ax[0, 1].bar([s + 0.2 for s in spots], [r[3] / 1e6 for r in rows], 0.4, color=GREY, label="Target")
    ax[0, 1].set_xticks(list(spots), [r[0] for r in rows])
    ax[0, 1].legend(frameon=False)
    ax[0, 1].set_title("2025 revenue against target (millions)")

    for axis, name, color, heading in ((ax[1, 0], "category_performance", BLUE, "Profit margin by category"),
                                       (ax[1, 1], "discount_impact", ORANGE, "Profit margin by discount")):
        rows = results[name][1]
        bars = axis.bar([r[0].split(". ")[-1] for r in rows], [r[3] * 100 for r in rows], color=color, width=0.55)
        axis.bar_label(bars, fmt="%.1f%%")
        axis.set_yticks([])
        axis.set_title(heading)

    for axis in ax.flat:
        axis.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(REPORTS / "dashboard.png", dpi=110)


def main():
    REPORTS.mkdir(exist_ok=True)
    con = sqlite3.connect(ROOT / "sales.db")
    load_raw(con)
    for name in ("01_schema.sql", "02_clean.sql"):
        con.executescript((ROOT / "sql" / name).read_text(encoding="utf-8"))
    check(con)
    results = run_analysis(con)
    export_clean(con)
    con.close()
    write_excel(results)
    write_image(results)
    print(f"Ran {len(results)} queries. Reports are in {REPORTS}")


if __name__ == "__main__":
    main()
