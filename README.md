<div align="center">

# 🚚 Supply Chain Warehouse
## dbt + Databricks + Power BI

**From raw monthly order files to a tested warehouse and a client-ready
Power BI report — with incremental loading, data-quality tests and
manual, credit-friendly refresh.**

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://docs.python.org/3/)
[![uv](https://img.shields.io/badge/uv-package_manager-DE5FE9?style=for-the-badge&logo=uv&logoColor=white)](https://docs.astral.sh/uv/)
[![pandas](https://img.shields.io/badge/pandas-data_prep-150458?style=for-the-badge&logo=pandas&logoColor=white)](https://pandas.pydata.org/docs/)
[![Databricks](https://img.shields.io/badge/Databricks-Unity_Catalog-FF3621?style=for-the-badge&logo=databricks&logoColor=white)](https://docs.databricks.com/)
[![dbt](https://img.shields.io/badge/dbt-Core-FF694B?style=for-the-badge&logo=dbt&logoColor=white)](https://docs.getdbt.com/)
[![Power BI](https://img.shields.io/badge/Power_BI-Import_Model-F2C811?style=for-the-badge&logo=powerbi&logoColor=black)](https://learn.microsoft.com/en-us/power-bi/)
[![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-CI-2088FF?style=for-the-badge&logo=githubactions&logoColor=white)](https://docs.github.com/en/actions)
[![GitHub](https://img.shields.io/badge/GitHub-shubhamthakur9771-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/shubhamthakur9771?tab=repositories)

[💼 My GitHub](https://github.com/shubhamthakur9771?tab=repositories) ·
[📦 All Repositories](https://github.com/shubhamthakur9771?tab=repositories) ·
[🐍 Python Docs](https://docs.python.org/3/) ·
[🧱 dbt Docs](https://docs.getdbt.com/) ·
[🔥 Databricks Docs](https://docs.databricks.com/) ·
[📊 Power BI Docs](https://learn.microsoft.com/en-us/power-bi/)

</div>

---

## 🎯 The client problem

A worldwide retailer ships thousands of orders every month — and many
arrive late. Operations, finance and customer teams each look at
different spreadsheets, so nobody can answer three basic questions
with confidence:

| ❓ Business question | 💡 What this project delivers |
|---|---|
| Which shipping modes and regions fail most often? | Late-delivery rate by mode, region, market and country |
| How much money is exposed on late deliveries? | Sales at risk and estimated penalty exposure by mode |
| Do discounts actually hurt profit? | Discount vs margin analysis by category, department and product |

**The solution:** one trusted warehouse, one tested data model, and one
Power BI report where every number traces back to a dbt model and a
data-quality test. No more spreadsheet arguments.

## 🏆 Why this matters in today's market

- 📈 **Decision-ready data, not raw dumps** — star-schema modelling
  (fact + dimensions) that BI tools and analysts can query fast.
- 🔁 **Incremental by design** — monthly files merge in without
  reprocessing history, so cloud cost stays low as data grows.
- 🛡️ **Privacy first** — personal columns are removed before upload;
  they never reach the warehouse or Git.
- ✅ **Tested like software** — 16 dbt data tests plus CI on every
  push and pull request.
- 💸 **Credit-friendly refresh** — Power BI Import mode with manual
  refresh only; the warehouse is queried when new data lands,
  not on every click.
- 🧭 **Client-ready reporting** — Home Dashboard navigation,
  drill-through detail pages and a consistent theme.

## 🏗️ Architecture

```text
📁 Monthly raw CSV
   └─> 🐍 src/prepare.py        PII removed, columns standardised
       └─> 🗄️ Databricks Volume  supply_chain_dbt_databricks.raw.files
           └─> 🔀 MERGE          into raw.order_items on order_item_id
               └─> 🧱 dbt staging view   stg_order_items
                   └─> ⭐ dbt marts       fact_order_items + 5 dimensions
                       └─> 📊 Power BI    Import model, manual Service refresh
```

## 🧰 Tech stack

| Layer | Tool | Role |
|---|---|---|
| 🐍 Language | [Python 3.12](https://docs.python.org/3/) | File preparation and automation |
| 📦 Packaging | [uv](https://docs.astral.sh/uv/) | Project virtual environment, locked dependencies |
| 🐼 Data prep | [pandas](https://pandas.pydata.org/docs/) | Whitelist columns, parse dates, standardise names |
| 🔥 Warehouse | [Databricks](https://docs.databricks.com/) | Unity Catalog, SQL warehouse, Volumes |
| 🧱 Transformation | [dbt](https://docs.getdbt.com/) | Staging, star schema, tests, docs, lineage |
| 📊 Reporting | [Power BI](https://learn.microsoft.com/en-us/power-bi/) | 10-page report + 3 drill-through pages |
| 🤖 CI | [GitHub Actions](https://docs.github.com/en/actions) | dbt parse check on push / pull request |

## 📦 Data

Source: **DataCo Smart Supply Chain** dataset
([Mendeley Data](https://data.mendeley.com/), CC BY 4.0).

- 🧾 **180,519** order lines · **65,752** orders
- 📅 Order dates: **2015-01-01 → 2018-01-31**
- 🔐 Raw file has 53 columns including personal data.
  `prepare.py` reads only a **28-column whitelist**, so names,
  email, password and street never reach Databricks or Git.
- 💱 Currency is not stated in the source, so the report shows
  plain numbers.
- ⚠️ Delivery patterns in this sample look artificial
  (for example First Class is almost always late). Findings are
  sample-data analysis demonstrating method, not operational advice.
- 🏷️ Shipping penalty percentages are invented business rules for
  illustration and are labelled as such in the report.

## ⭐ Warehouse design

Dedicated Unity Catalog: **`supply_chain_dbt_databricks`**

| Object | Type | Grain / purpose |
|---|---|---|
| `raw.order_items` | table | Cleaned monthly batches, merged on `order_item_id` |
| `supply_chain.stg_order_items` | view | Typed, trimmed, standardised staging |
| `supply_chain.fact_order_items` | incremental table | One row per order line, merge strategy, 30-day lookback |
| `supply_chain.dim_customer` | table | Latest known attributes per customer |
| `supply_chain.dim_product` | table | One row per product |
| `supply_chain.dim_geography` | table | Market / region / country |
| `supply_chain.dim_date` | table | Dynamic calendar from min/max order date |
| `supply_chain.dim_shipping` | table | Shipping mode + invented penalty % |
| `supply_chain.shipping_penalty` | seed | Standard 5% · Second 8% · First 12% · Same Day 20% |

✅ **Data quality:** 16 dbt data tests — unique/not-null keys,
fact-to-dimension relationship tests, accepted late-flag values,
and a reconciliation test proving raw and fact row counts and
net sales match.

## 🔁 Incremental monthly loading

New data arrives as one file per month. Previous data is never
reprocessed in full and never lost.

```text
data/waiting/            raw monthly files not yet touched
data/incoming/           exactly one raw file to process now
data/ready_to_upload/    cleaned files safe to upload
data/archived_raw/       raw files already prepared
data/completed_files.txt tracking log — prevents reprocessing
```

### 📋 Monthly runbook

1. Move one file named `DataCoSupplyChainDataset_Mon_year.csv`
   from `data/waiting/` to `data/incoming/`.
2. Prepare it:

   ```bash
   uv run python src/prepare.py
   ```

   It stops if the file is already in `completed_files.txt`,
   writes `data/ready_to_upload/order_items_Mon_year.csv`,
   archives the raw file and logs completion.
3. Upload the cleaned file to the Databricks volume
   `supply_chain_dbt_databricks.raw.files`.
4. Run `sql/merge_raw_order_items.sql` with the new filename.
   Batches MERGE on `order_item_id`, so rerunning a month
   creates no duplicates.
5. Build and test the warehouse:

   ```bash
   set -a
   source .env
   set +a
   uv run dbt build --project-dir dbt --profiles-dir dbt
   ```

6. In Power BI Service, press **Refresh now** on the semantic model.
   Manual refresh only — no schedule, no wasted credits.

### 🧪 Incremental load test

The full dataset was split into 5 date partitions and loaded one by one:

| Partition | Rows | Cumulative | Status |
|---|---:|---:|---|
| Aug_2015 | 41,602 | 41,602 | ✅ loaded |
| Apr_2016 | 41,566 | 83,168 | ✅ loaded |
| Dec_2016 | 42,032 | 125,200 | ✅ loaded |
| Aug_2017 | 41,573 | 166,773 | ✅ loaded + Service refresh verified |
| Jan_2018 | 13,746 | 180,519 | 🧪 kept aside as repeatable refresh test |

Expected final figures at full load: net sales ≈ **33.05M**,
profit ≈ **3.97M**, late delivery rate ≈ **54.8%**.

## 📊 Power BI report

Import mode against Databricks — the warehouse is queried only on
refresh. The report opens on the **Home Dashboard**.

| # | Page | What it answers |
|---|---|---|
| 1 | 🏠 Home Dashboard | KPIs, trends, navigation to every page |
| 2 | 📈 Executive Overview | Sales, profit and margin at a glance |
| 3 | 🚚 Delivery Performance | Where and how deliveries fail |
| 4 | 💸 Money at Risk | Sales and penalty exposure on late lines |
| 5 | 📦 Products and Profit | Category/product profitability |
| 6 | 👥 Customers | Segments, states, top customers |
| 7 | 🌍 Geography and Markets | Market, region and country performance |
| 8 | 🏷️ Discount and Profitability | Do discounts hurt margin? |
| 9 | ⚙️ Operations and Order Status | Status, payment and delay patterns |
| 10 | 🧪 Data Quality and Definitions | Coverage, definitions, refresh flow |

Plus 3 hidden drill-through pages — **Country Detail**,
**Product Detail**, **Customer Detail**. Every page except Home has
a back button before the title banner: main pages return to the
Home Dashboard, drill-through pages return to the source page.

🎨 Theme: `powerbi/theme.json`

## 🚀 Setup

```bash
uv sync
cp dbt/profiles.example.yml dbt/profiles.yml
```

Create a local `.env` in the project root (never committed):

```text
DATABRICKS_HOST=<your-databricks-host>
DATABRICKS_HTTP_PATH=<your-sql-warehouse-http-path>
DATABRICKS_TOKEN=<your-personal-access-token>
```

Create the catalog, schema and volume in Databricks:

```sql
CREATE CATALOG IF NOT EXISTS supply_chain_dbt_databricks;
CREATE SCHEMA IF NOT EXISTS supply_chain_dbt_databricks.raw;
CREATE VOLUME IF NOT EXISTS supply_chain_dbt_databricks.raw.files;
```

Check the connection:

```bash
set -a
source .env
set +a
uv run dbt debug --project-dir dbt --profiles-dir dbt
```

## 🔐 Security notes

- `.env`, `dbt/profiles.yml`, raw data and report binaries are git-ignored.
- The Databricks token lives only in the local `.env` and in Power BI
  data-source credentials — never in Git or report files.
- Power BI host/HTTP path are report parameters set locally in
  Power BI Desktop. Do not commit a saved copy with real values.

## ⚠️ Limitations

- Sample data with artificial delivery patterns — insights demonstrate
  method, not operational truth.
- Shipping penalty percentages are invented.
- Currency is not stated in the source data.
- Databricks Free Edition is for non-commercial use with quota limits;
  client work needs a paid workspace.
- Customer dimension is current-state only (no history tracking).

## 🗺️ Lineage

![Supply Chain Warehouse dbt lineage](docs/lineage.png)

---

<div align="center">

### 👨‍💻 Built by [Shubham Kumar](https://github.com/shubhamthakur9771?tab=repositories)

[![GitHub](https://img.shields.io/badge/GitHub-shubhamthakur9771-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/shubhamthakur9771?tab=repositories)
[![Repositories](https://img.shields.io/badge/View-My_Repositories-1F4E79?style=for-the-badge&logo=github&logoColor=white)](https://github.com/shubhamthakur9771?tab=repositories)

⭐ If this project helped you, consider starring the repo.

**Happy Coding! 💻✨**

*Built with ❤️, dbt, Databricks and a lot of late-delivery data.*

</div>
