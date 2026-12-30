# Supply Chain Delivery Analytics — Power BI report (v2)

Industrial / client-showcase version: **10 pages + 3 hidden drill-through pages**, Import mode from Databricks, manual refresh only.

## Pages
1. **Home Dashboard** — KPI strip, sales trend, late rate by mode, key insights, navigation buttons to every section
2. Executive Overview · 3. Delivery Performance · 4. Money at Risk · 5. Products and Profit
6. Customers · 7. Geography and Markets · 8. Discount and Profitability
9. Operations and Order Status · 10. Data Quality and Definitions

Every section page has a **Back button** (top-left, before the title banner) and synced Year / Market slicers.

## Drill-through
Right-click a **country** (any country visual) → Drill through → **Country Detail**.
Right-click a **product** → **Product Detail**. Right-click a **customer_id** → **Customer Detail**.
Drill-through pages are hidden from tabs and have their own Back button.
If right-click drill-through does not appear in your Desktop version: select the drill page, check
Visualizations → Drill through field is set (order_country / product_name / customer_id), then save.

## Open and connect (Windows, Power BI Desktop)
1. Unzip, open `supply_chain.pbip`.
2. Transform data → Manage parameters: set `DatabricksHost` (no https://) and `DatabricksHttpPath`
   from your `.env` values. No token or host is stored in this zip.
3. Close & Apply / Refresh → authentication: **Personal Access Token** → paste token in Power BI only.
4. Import loads 6 tables from catalog `supply_chain_dbt_databricks`, schema `supply_chain`.
   Partitions 1–3 check: fact 125,200 rows. Full load check: 180,519 rows, Net Sales 33,054,402.
5. Theme: embedded. If it does not apply: View → Themes → Browse for themes → `theme.json` in this folder.
6. Publish to workspace **Data Engineering Portfolio**, folder P2.
7. Power BI Service → semantic model Settings → Data source credentials → enter the token once.

## Refresh (optimal Databricks credits)
Import mode + **manual Refresh now in Power BI Service only**. No scheduled refresh, no DirectQuery:
Databricks is queried only when you press Refresh. After loading new partitions and running
`dbt build`, press Refresh now in Service and the report updates directly from Databricks —
no files copied to Windows, no Desktop refresh needed.
Token expiry: if refresh fails after ~10 Jan 2027, generate a new Databricks token and update
Service data source credentials (and `.env` for dbt). Nothing else changes.

## Notes / limitations
- Penalty percentages are illustrative (made up), labelled on Money at Risk page.
- Sample data: delivery patterns look artificial (First Class almost always late).
- Currency not stated in source; plain numbers. Country names partly Spanish, so bars not maps.
- Saving the PBIP after entering parameters writes host/path into local files; do not push that
  copy to a public repo unchecked. Keep the placeholder copy for GitHub.
- Not live-tested in Power BI Desktop here: first open verifies connector, buttons and drill-through.
