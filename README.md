# Sales Performance Dashboard & Business Insights

SQL analysis of two years of sales orders: cleaning messy exports, joining them into one sales view, and reporting
on revenue trends, regional performance and profit margins.

**Tech:** SQL (SQLite), Excel, Python, DAX for Power BI

> The data is a generated sample for a made-up office supplies company. It does not come from any real business,
> so the findings below show the method and not real results.

![Dashboard](reports/dashboard.png)

## Findings

- **Growth:** revenue rose 18.4% in 2025, from INR 68.4M to INR 81.1M. The profit margin stayed at 22.6%.
- **Season:** October is the strongest month in both years.
- **Regions:** in 2025, South (105%) and East (114%) beat their targets. West (96%) and North (91%) missed them, and
  North missed in 2024 too.
- **Categories:** Electronics brings in 59% of revenue at a 15.8% margin. Furniture earns 31.1% and more total profit.
- **Discounts:** lines discounted by more than 10% earn a 10.0% margin, against 26.5% with no discount.

**Worth looking at next:** a limit on discounts above 10%, and why North keeps missing its target.

## What the SQL does

| File | Purpose |
|---|---|
| [sql/01_schema.sql](sql/01_schema.sql) | Tables with keys, checks and indexes |
| [sql/02_clean.sql](sql/02_clean.sql) | Cleans the raw data and joins it into the `v_sales` view |
| [sql/03_analysis.sql](sql/03_analysis.sql) | Seven analysis queries using joins, subqueries, aggregations and window functions |

Problems fixed during cleaning: duplicate orders, two date formats, inconsistent region names, blank discounts and
lines with zero quantity.

## Reports

- [reports/sales_dashboard.xlsx](reports/sales_dashboard.xlsx): Excel dashboard with KPIs, charts and a sheet per query
- [data/clean/sales_clean.csv](data/clean/sales_clean.csv): cleaned data, ready for Power BI
- [powerbi/](powerbi/README.md): DAX measures and steps to build the Power BI report

## Run it

Requires Python 3.10 or newer.

```bash
git clone https://github.com/ajaymahadevan2000-sudo/sales_performance_dashboard.git
cd sales_performance_dashboard
pip install -r requirements.txt
python src/generate_data.py   # creates data/raw
python src/build.py           # runs the SQL, checks the result and writes the reports
```

This also creates `sales.db`, which you can open in any SQLite tool to try the queries yourself. GitHub Actions
rebuilds the data and reports whenever the SQL or Python changes.
