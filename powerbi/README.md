# Building the Power BI report

The `.pbix` file is not in this repo yet. These steps build it from the cleaned data.

1. In Power BI Desktop, choose **Get data > Text/CSV** and load `data/clean/sales_clean.csv` and
   `data/raw/targets.csv`. Check that `order_date` has the Date type.
2. Choose **Modeling > New table** and add a date table:

   ```
   Date = ADDCOLUMNS ( CALENDAR ( DATE ( 2024, 1, 1 ), DATE ( 2025, 12, 31 ) ), "Year", YEAR ( [Date] ), "Month", FORMAT ( [Date], "YYYY-MM" ) )
   ```

3. Mark it as a date table, then relate `Date[Date]` to `sales_clean[order_date]` (one to many).
   Leave `targets` unrelated, because the measure matches it.
4. Add the measures from [measures.dax](measures.dax).
5. Build the page:

   | Visual | Fields |
   |---|---|
   | Cards | Total Revenue, Revenue Growth, Profit Margin, Orders, Average Order Value |
   | Line chart | `Date[Month]`, Total Revenue |
   | Clustered column chart | `sales_clean[region]`, Total Revenue, Target Revenue |
   | Bar chart | `sales_clean[category]`, Profit Margin |
   | Table | `product_name`, Total Revenue, Profit Margin |
   | Slicers | `Date[Year]`, `region`, `segment`, `channel` |

6. Set the year slicer to 2025 and compare the cards with `reports/sales_dashboard.xlsx`. They should match.
7. Save as `powerbi/sales_dashboard.pbix` and add it to the repo with a screenshot.
