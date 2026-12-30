# Supply Chain Warehouse — Complete Project Documentation

> **Purpose of this document:** follow it top to bottom to recreate this
> project from scratch, test it, and publish it. Every command and every
> code block used in the project is included, with an explanation of what
> it does and why it is configured that way.

**Author:** Shubham Kumar — https://github.com/shubhamthakur9771?tab=repositories
**Repository name:** `supply-chain-dbt-databricks`
**Stack:** Python 3.12 · uv · pandas · Databricks · dbt · Power BI · GitHub Actions

---

## Table of contents

1. [What this project is](#1-what-this-project-is)
2. [Architecture and design decisions](#2-architecture-and-design-decisions)
3. [Prerequisites](#3-prerequisites)
4. [Phase 1 — Project setup with uv](#4-phase-1--project-setup-with-uv)
5. [Phase 2 — Databricks setup](#5-phase-2--databricks-setup)
6. [Phase 3 — Data preparation and incremental loading design](#6-phase-3--data-preparation-and-incremental-loading-design)
7. [Phase 4 — dbt project configuration](#7-phase-4--dbt-project-configuration)
8. [Phase 5 — dbt models, seed and tests](#8-phase-5--dbt-models-seed-and-tests)
9. [Phase 6 — First load and partition test](#9-phase-6--first-load-and-partition-test)
10. [Phase 7 — CI with GitHub Actions](#10-phase-7--ci-with-github-actions)
11. [Phase 8 — Power BI report](#11-phase-8--power-bi-report)
12. [Phase 9 — Documentation, screenshots and README](#12-phase-9--documentation-screenshots-and-readme)
13. [Verification checklist and expected figures](#13-verification-checklist-and-expected-figures)
14. [Troubleshooting](#14-troubleshooting)
15. [Phasewise Git commits and GitHub push](#15-phasewise-git-commits-and-github-push)

---

## 1. What this project is

A worldwide retailer ships orders globally and many deliveries arrive
after the promised date. Operations, finance and customer teams each
calculate late-delivery numbers differently, so nobody trusts the result.

This project builds **one trusted warehouse and one report** answering:

1. Which shipping modes and regions fail most often?
2. How much sales value is exposed on late deliveries?
3. Do discounts hurt profit?

### Data

| Item | Detail |
|---|---|
| Source | DataCo Smart Supply Chain dataset, Mendeley Data, CC BY 4.0 |
| Size | 180,519 order lines, 65,752 orders, 53 raw columns |
| Date range | 2015-01-01 to 2018-01-31 |
| Encoding | latin-1 |
| Personal data | Raw file contains names, email, password and street. These are **never read** by the preparation script |
| Currency | Not stated in source — report shows plain numbers |
| Shipping penalty | Invented business rule (seed table), labelled as made up in the report |
| Data quality note | Delivery patterns look artificial (First Class is almost always late). Present findings as sample-data analysis |

Download `DataCoSupplyChainDataset.csv` from Mendeley Data and keep it
only in the local `data/` folder. Never commit it.

---

## 2. Architecture and design decisions

```text
Monthly raw CSV
  -> src/prepare.py
       reads only 28 whitelisted columns (PII never loaded)
       renames to snake_case, parses dates
  -> data/ready_to_upload/order_items_Mon_year.csv
  -> Databricks Volume: supply_chain_dbt_databricks.raw.files
  -> MERGE INTO raw.order_items ON order_item_id
  -> dbt staging view: stg_order_items
  -> dbt marts: fact_order_items (incremental merge) + 5 dimensions
  -> Power BI Import model
  -> manual refresh from Power BI Service
```

### Key decisions and why

| Decision | Reason |
|---|---|
| One name everywhere: folder/repo `supply-chain-dbt-databricks`, dbt internal name `supply_chain_dbt_databricks` | dbt does not allow hyphens in project names, so underscores are used inside dbt only |
| Dedicated Databricks catalog `supply_chain_dbt_databricks` | Everything for this project lives in one catalog, separate from the default `workspace` catalog |
| uv + project `.venv` only, never global installs | Reproducible environment; `uv run` always uses project dependencies |
| Monthly incremental files | New month loads without reprocessing history and without losing old data |
| MERGE on `order_item_id` at raw and fact level | Rerunning the same month creates no duplicates (idempotent) |
| Fact incremental filter with 30-day lookback | Late-arriving rows and corrections near month-end are picked up |
| Dimensions rebuild from full staging history | Dimensions are small; new customers/products/geographies/dates appear automatically |
| Dynamic `dim_date` from min/max order date | Calendar always matches loaded data; no hardcoded years |
| Power BI Import mode, manual refresh only | Databricks is queried only on refresh — optimal credit use; DirectQuery would query on every click |
| Token only in `.env` and Power BI credentials | Secrets never enter Git or report files |

---

## 3. Prerequisites

- macOS or Linux terminal
- Python 3.12
- [uv](https://docs.astral.sh/uv/) installed
- VS Code (or any editor)
- Databricks workspace (Free Edition works for this demo; client work needs a paid workspace)
- Power BI Desktop (Windows) and Power BI Service account
- Git and a GitHub account

Check tools:

```bash
python3 --version
uv --version
git --version
```

---

## 4. Phase 1 — Project setup with uv

Create the project. `uv init` creates the folder, `pyproject.toml`,
`.python-version`, `README.md` and a starter package under `src/`.

```bash
uv init supply-chain-dbt-databricks --python 3.12
cd supply-chain-dbt-databricks
```

Install dependencies **into the project virtual environment only**.
Never use global `pip install` for this project.

```bash
uv add dbt-databricks pandas
```

This creates `.venv/` and `uv.lock`, and records dependencies in
`pyproject.toml`. Expected versions at build time:
CPython 3.12.16, dbt-core 1.12.8, dbt-databricks 1.13.2, pandas 3.1.2.
Stay on dbt Core v1; ignore dbt v2 upgrade notices.

Verify:

```bash
uv run python --version
uv run dbt --version
```

Create the folder structure. `-p` creates parent folders as needed and
does not error if a folder already exists.

```bash
mkdir -p src
mkdir -p data/waiting
mkdir -p data/incoming
mkdir -p data/ready_to_upload
mkdir -p data/archived_raw
mkdir -p dbt/models/staging
mkdir -p dbt/models/marts
mkdir -p dbt/seeds
mkdir -p dbt/tests
mkdir -p sql
mkdir -p powerbi
mkdir -p docs/powerbi-screenshots
mkdir -p .github/workflows
```

Final structure:

```text
supply-chain-dbt-databricks/
  .github/workflows/ci.yml
  .gitignore
  .env                  (local only, git-ignored)
  README.md
  pyproject.toml
  uv.lock
  src/
    prepare.py
    split_dataset.py
    supply_chain_dbt_databricks/   (uv starter package, leave it)
  sql/
    merge_raw_order_items.sql
  dbt/
    dbt_project.yml
    profiles.example.yml
    profiles.yml        (local only, git-ignored)
    models/
      staging/
        sources.yml
        stg_order_items.sql
      marts/
        fact_order_items.sql
        dim_customer.sql
        dim_product.sql
        dim_geography.sql
        dim_date.sql
        dim_shipping.sql
        schema.yml
    seeds/
      shipping_penalty.csv
    tests/
      assert_totals_match_source.sql
  powerbi/
    theme.json
  docs/
    lineage.png
    powerbi-screenshots/
  data/                 (local only, git-ignored)
    waiting/
    incoming/
    ready_to_upload/
    archived_raw/
    completed_files.txt
```

### `.gitignore`

Create or extend `.gitignore` so secrets, data and generated files
never enter Git:

```text
# Python-generated files
__pycache__/
*.py[oc]
build/
dist/
wheels/
*.egg-info

# Virtual environments
.venv

# Secrets and local config
.env
*.env
profiles.yml
.databricks/

# Data and report binaries
data/
*.pbix
.pbi/

# dbt generated output
target/
logs/

# macOS
.DS_Store
```

Verify ignored paths are really ignored:

```bash
git status --short
git check-ignore .env dbt/profiles.yml data
```

The second command must print all three paths.

---

## 5. Phase 2 — Databricks setup

### 5.1 Get connection details

1. Open Databricks → **SQL Warehouses** → your warehouse →
   **Connection details**. Note the **host** and **HTTP path**.
2. Profile icon → **Settings** → **Developer** → **Access tokens** →
   **Generate new token**. Set a comment such as
   `supply-chain-dbt-databricks` and an expiry (for example 14 or 90 days).
   Copy the token once; it is shown only at creation.

### 5.2 Create catalog, schema and volume

Run in the Databricks SQL editor, one statement at a time:

```sql
CREATE CATALOG IF NOT EXISTS supply_chain_dbt_databricks;
```

```sql
CREATE SCHEMA IF NOT EXISTS supply_chain_dbt_databricks.raw;
```

```sql
CREATE VOLUME IF NOT EXISTS supply_chain_dbt_databricks.raw.files;
```

- `raw` schema holds the landing table `raw.order_items`.
- `raw.files` volume holds uploaded cleaned CSV files at
  `/Volumes/supply_chain_dbt_databricks/raw/files/`.
- dbt creates the `supply_chain` schema for marts on first build.

### 5.3 Local `.env`

Create `.env` in the project root. No quotes, no spaces around `=`,
host without `https://` and without trailing slash:

```text
DATABRICKS_HOST=<your-host>
DATABRICKS_HTTP_PATH=<your-http-path>
DATABRICKS_TOKEN=<your-token>
```

Load it into the terminal before dbt commands. Run each command
separately:

```bash
set -a
```

```bash
source .env
```

```bash
set +a
```

`set -a` exports variables defined while sourcing, so dbt can read
them with `env_var()`. Never print or commit `.env`.

> Token expiry: when the token expires, generate a new one and update
> `.env` and Power BI data-source credentials. Nothing else changes.

---

## 6. Phase 3 — Data preparation and incremental loading design

### 6.1 Monthly file design

Raw files are named by month:

```text
DataCoSupplyChainDataset_Mon_year.csv
Example: DataCoSupplyChainDataset_Feb_2018.csv
```

`Mon` is the 3-letter month, `year` is the 4-digit year. Each file
contains only that period's data.

| Folder | Meaning |
|---|---|
| `data/waiting/` | Raw files not yet touched. Nothing is processed from here |
| `data/incoming/` | Exactly one raw file to process now |
| `data/ready_to_upload/` | Cleaned files safe to upload to Databricks |
| `data/archived_raw/` | Raw files already prepared |
| `data/completed_files.txt` | Log of completed raw filenames |

Rules:

- `waiting/`, `incoming/` and `archived_raw/` contain personal data.
  Never upload or commit them.
- Only `ready_to_upload/` files are uploaded.
- `prepare.py` refuses zero or multiple files in `incoming/`.
- `prepare.py` refuses a filename already in `completed_files.txt`.

### 6.2 `src/prepare.py`

What it does, step by step:

1. Finds exactly one CSV in `data/incoming/`.
2. Checks the tracking log so a file is never processed twice.
3. Reads **only** the 28 whitelisted columns, so personal columns are
   never even loaded into memory.
4. Renames columns to snake_case and reorders them.
5. Parses order and shipping timestamps.
6. Writes a UTF-8 cleaned CSV to `data/ready_to_upload/`.
7. Only after a successful write: logs completion and archives the raw file.

```python
"""Prepare one monthly raw file for upload.

Reads exactly one CSV from data/incoming, keeps only whitelisted
columns so personal data never leaves this step, writes a cleaned
file to data/ready_to_upload, archives the raw file and logs it.
"""

import shutil
from pathlib import Path

import pandas as pd

# Raw column name -> clean column name.
# Only these columns are read from the raw file.
COLS = {
    "Order Item Id": "order_item_id",
    "Order Id": "order_id",
    "order date (DateOrders)": "order_ts",
    "shipping date (DateOrders)": "shipping_ts",
    "Type": "payment_type",
    "Order Status": "order_status",
    "Delivery Status": "delivery_status",
    "Late_delivery_risk": "late_delivery_flag",
    "Days for shipping (real)": "days_actual",
    "Days for shipment (scheduled)": "days_scheduled",
    "Shipping Mode": "shipping_mode",
    "Customer Id": "customer_id",
    "Customer Segment": "customer_segment",
    "Customer City": "customer_city",
    "Customer State": "customer_state",
    "Customer Country": "customer_country",
    "Product Card Id": "product_id",
    "Product Name": "product_name",
    "Category Name": "category_name",
    "Department Name": "department_name",
    "Market": "market",
    "Order Region": "order_region",
    "Order Country": "order_country",
    "Order Item Quantity": "quantity",
    "Sales": "gross_sales",
    "Order Item Discount": "discount",
    "Order Item Total": "net_sales",
    "Order Profit Per Order": "profit",
}

INCOMING_DIR = Path("data/incoming")
READY_DIR = Path("data/ready_to_upload")
ARCHIVE_DIR = Path("data/archived_raw")
LOG_FILE = Path("data/completed_files.txt")


def read_completed_files():
    if not LOG_FILE.exists():
        return set()

    lines = LOG_FILE.read_text(encoding="utf-8").splitlines()
    completed = set()

    for line in lines:
        name = line.strip()
        if name:
            completed.add(name)

    return completed


def main():
    READY_DIR.mkdir(parents=True, exist_ok=True)
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)

    incoming_files = sorted(INCOMING_DIR.glob("*.csv"))

    if len(incoming_files) == 0:
        raise SystemExit("No CSV file found in data/incoming")

    if len(incoming_files) > 1:
        raise SystemExit("Put exactly one CSV file in data/incoming")

    raw_path = incoming_files[0]
    raw_name = raw_path.name

    completed = read_completed_files()

    if raw_name in completed:
        raise SystemExit(f"Already completed: {raw_name}")

    output_name = raw_name.replace("DataCoSupplyChainDataset", "order_items")
    output_path = READY_DIR / output_name

    df = pd.read_csv(
        raw_path,
        encoding="latin-1",
        usecols=list(COLS.keys()),
    )

    df = df.rename(columns=COLS)
    df = df[list(COLS.values())]

    df["order_ts"] = pd.to_datetime(df["order_ts"], format="%m/%d/%Y %H:%M")
    df["shipping_ts"] = pd.to_datetime(df["shipping_ts"], format="%m/%d/%Y %H:%M")

    df.to_csv(
        output_path,
        index=False,
        encoding="utf-8",
        date_format="%Y-%m-%d %H:%M:%S",
    )

    print(len(df), "rows")
    print(df["order_id"].nunique(), "orders")
    print(df["order_ts"].min(), "to", df["order_ts"].max())
    print("Wrote", output_path)

    with LOG_FILE.open("a", encoding="utf-8") as log:
        log.write(raw_name + "\n")

    shutil.move(str(raw_path), str(ARCHIVE_DIR / raw_name))
    print("Archived", raw_name)


if __name__ == "__main__":
    main()
```

Cleaned header (28 columns, verified):

```text
order_item_id,order_id,order_ts,shipping_ts,payment_type,order_status,delivery_status,late_delivery_flag,days_actual,days_scheduled,shipping_mode,customer_id,customer_segment,customer_city,customer_state,customer_country,product_id,product_name,category_name,department_name,market,order_region,order_country,quantity,gross_sales,discount,net_sales,profit
```

Run it:

```bash
uv run python src/prepare.py
```

### 6.3 Optional: split the full dataset into test partitions

To prove incremental loading, split the full raw file into five date
partitions named by end month, then load them one by one.

`src/split_dataset.py`:

```python
"""Split the full raw dataset into five date partitions.

One-time test script. Partitions are loaded one by one to prove
incremental loading works.
"""

import pandas as pd

PARTITIONS = [
    ("DataCoSupplyChainDataset_Aug_2015.csv", "2015-01-01", "2015-09-01"),
    ("DataCoSupplyChainDataset_Apr_2016.csv", "2015-09-01", "2016-05-01"),
    ("DataCoSupplyChainDataset_Dec_2016.csv", "2016-05-01", "2017-01-01"),
    ("DataCoSupplyChainDataset_Aug_2017.csv", "2017-01-01", "2017-09-01"),
    ("DataCoSupplyChainDataset_Jan_2018.csv", "2017-09-01", "2018-02-01"),
]

df = pd.read_csv(
    "data/DataCoSupplyChainDataset.csv",
    encoding="latin-1",
)

df["_order_date"] = pd.to_datetime(
    df["order date (DateOrders)"],
    format="%m/%d/%Y %H:%M",
)

total = 0

for filename, start, end in PARTITIONS:
    mask = (df["_order_date"] >= start) & (df["_order_date"] < end)
    part = df[mask].drop(columns=["_order_date"])

    output_path = "data/waiting/" + filename
    part.to_csv(output_path, index=False, encoding="latin-1")

    print(filename, len(part), "rows")
    total = total + len(part)

print("Total", total, "rows")
```

Run and verify line counts (rows + 1 header each):

```bash
uv run python src/split_dataset.py
wc -l data/waiting/*.csv
```

Expected:

| Partition | Period | Rows |
|---|---|---:|
| Aug_2015 | 2015-01-01 to 2015-08-31 | 41,602 |
| Apr_2016 | 2015-09-01 to 2016-04-30 | 41,566 |
| Dec_2016 | 2016-05-01 to 2016-12-31 | 42,032 |
| Aug_2017 | 2017-01-01 to 2017-08-31 | 41,573 |
| Jan_2018 | 2017-09-01 to 2018-01-31 | 13,746 |
| **Total** | | **180,519** |

### 6.4 Raw merge template

`sql/merge_raw_order_items.sql` — change only the filename per load.
MERGE on `order_item_id` makes rerunning a month safe: existing rows
update, new rows insert, nothing duplicates.

```sql
-- Merge one cleaned monthly batch into the raw table.
-- Change only the filename in the volume path for each load.

MERGE INTO supply_chain_dbt_databricks.raw.order_items AS target
USING (
    SELECT *
    FROM read_files(
        '/Volumes/supply_chain_dbt_databricks/raw/files/order_items_Aug_2015.csv',
        format => 'csv',
        header => true,
        inferSchema => true,
        multiLine => true,
        escape => '"'
    )
) AS source
ON target.order_item_id = source.order_item_id
WHEN MATCHED THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *;
```

First load only: create the raw table from partition 1.

```sql
CREATE OR REPLACE TABLE supply_chain_dbt_databricks.raw.order_items AS
SELECT *
FROM read_files(
    '/Volumes/supply_chain_dbt_databricks/raw/files/order_items_Aug_2015.csv',
    format => 'csv',
    header => true,
    inferSchema => true,
    multiLine => true,
    escape => '"'
);
```

> `CREATE OR REPLACE` is only for the initial load. After that, always
> MERGE monthly batches. Replacing raw with a partial batch would lose history.

Verify raw types and count:

```sql
DESCRIBE supply_chain_dbt_databricks.raw.order_items;
SELECT COUNT(*) FROM supply_chain_dbt_databricks.raw.order_items;
```

Expected types: IDs/flag/days/quantity `int`, timestamps `timestamp`,
descriptive fields `string`, money fields `double`, plus Databricks'
automatic `_rescued_data` column (staging selects explicit columns,
so it never reaches the marts).

---

## 7. Phase 4 — dbt project configuration

### 7.1 `dbt/dbt_project.yml`

Project name and profile use underscores because dbt does not allow
hyphens. Staging models materialize as views (always current, no
storage cost), marts as tables (fast for Power BI).

```yaml
name: supply_chain_dbt_databricks
version: "1.0"
profile: supply_chain_dbt_databricks
model-paths: ["models"]
seed-paths: ["seeds"]
test-paths: ["tests"]
models:
  supply_chain_dbt_databricks:
    staging: {+materialized: view}
    marts: {+materialized: table}
```

### 7.2 `dbt/profiles.example.yml`

Safe to commit: real values come from environment variables.
Use 2-space YAML indentation.

```yaml
supply_chain_dbt_databricks:
  target: dev
  outputs:
    dev:
      type: databricks
      catalog: supply_chain_dbt_databricks
      schema: supply_chain
      host: "{{ env_var('DATABRICKS_HOST') }}"
      http_path: "{{ env_var('DATABRICKS_HTTP_PATH') }}"
      token: "{{ env_var('DATABRICKS_TOKEN') }}"
      threads: 4
```

Copy it to the local profile (git-ignored):

```bash
cp dbt/profiles.example.yml dbt/profiles.yml
```

### 7.3 Test the connection

Load `.env` first (Section 5.3), then:

```bash
uv run dbt debug --project-dir dbt --profiles-dir dbt
```

Expected: **All checks passed.**

> Always run dbt from the project root with
> `--project-dir dbt --profiles-dir dbt`. Plain `dbt build` from root
> fails with "No dbt_project.yml found", and plain `dbt` without
> `uv run` may use a global install.

---

## 8. Phase 5 — dbt models, seed and tests

Architecture inside dbt:

```text
raw.order_items (source)
  -> stg_order_items (view)
       -> fact_order_items (incremental merge)
       -> dim_customer
       -> dim_product
       -> dim_geography
       -> dim_date
shipping_penalty (seed)
  -> dim_shipping
```

### 8.1 Seed: `dbt/seeds/shipping_penalty.csv`

Invented penalty percentages per shipping mode. A seed is the right
home for a small business-rule lookup that does not come from a
source system: it is versioned in Git and loaded by dbt as a table.

```csv
shipping_mode,penalty_pct
Standard Class,0.05
Second Class,0.08
First Class,0.12
Same Day,0.20
```

### 8.2 Source: `dbt/models/staging/sources.yml`

Declares the raw table so models reference it with `source()` and it
appears in lineage. Catalog comes from the profile, so this resolves
to `supply_chain_dbt_databricks.raw.order_items`.

```yaml
version: 2

sources:
  - name: raw
    schema: raw
    tables:
      - name: order_items
```

### 8.3 Staging: `dbt/models/staging/stg_order_items.sql`

One job: type, trim and standardise. Explicit column list excludes
`_rescued_data`. `geography_key` is a hash of market/region/country
so the fact can join to `dim_geography` on one key.

```sql
select
    cast(order_item_id as bigint) as order_item_id,
    cast(order_id as bigint) as order_id,
    cast(order_ts as timestamp) as order_ts,
    cast(order_ts as date) as order_date,
    cast(shipping_ts as date) as shipping_date,
    payment_type,
    order_status,
    delivery_status,
    shipping_mode,
    cast(late_delivery_flag as int) as late_delivery_flag,
    cast(days_actual as int) as days_actual,
    cast(days_scheduled as int) as days_scheduled,
    cast(customer_id as bigint) as customer_id,
    customer_segment,
    customer_city,
    customer_state,
    customer_country,
    cast(product_id as bigint) as product_id,
    trim(product_name) as product_name,
    trim(category_name) as category_name,
    trim(department_name) as department_name,
    market,
    order_region,
    order_country,
    md5(concat(market, '|', order_region, '|', order_country)) as geography_key,
    cast(quantity as int) as quantity,
    cast(gross_sales as decimal(14, 2)) as gross_sales,
    cast(discount as decimal(14, 2)) as discount,
    cast(net_sales as decimal(14, 2)) as net_sales,
    cast(profit as decimal(14, 2)) as profit
from {{ source('raw', 'order_items') }}
```

### 8.4 Fact: `dbt/models/marts/fact_order_items.sql`

Grain: **one row per order line**. Incremental merge on
`order_item_id`. The 30-day lookback reloads recent dates so
late-arriving rows and corrections are merged, not missed.
First run loads everything; later runs process only recent data.

```sql
{{ config(
    materialized='incremental',
    unique_key='order_item_id',
    incremental_strategy='merge'
) }}

select
    order_item_id,
    order_id,
    order_date,
    shipping_date,
    customer_id,
    product_id,
    geography_key,
    shipping_mode,
    order_status,
    delivery_status,
    payment_type,
    late_delivery_flag,
    days_actual,
    days_scheduled,
    days_actual - days_scheduled as delay_days,
    quantity,
    gross_sales,
    discount,
    net_sales,
    profit
from {{ ref('stg_order_items') }}
{% if is_incremental() %}
where order_date >= (
    select date_add(max(order_date), -30)
    from {{ this }}
)
{% endif %}
```

### 8.5 Dimension: `dbt/models/marts/dim_customer.sql`

Latest known attributes per customer (current-state, SCD Type 1).
Built from staging because the fact does not carry customer attributes.

```sql
with ranked as (

    select
        customer_id,
        customer_segment,
        customer_city,
        customer_state,
        customer_country,
        row_number() over (
            partition by customer_id
            order by order_ts desc, order_item_id desc
        ) as rn
    from {{ ref('stg_order_items') }}

)

select
    customer_id,
    customer_segment,
    customer_city,
    customer_state,
    customer_country
from ranked
where rn = 1
```

### 8.6 Dimension: `dbt/models/marts/dim_product.sql`

```sql
select
    product_id,
    max(product_name) as product_name,
    max(category_name) as category_name,
    max(department_name) as department_name
from {{ ref('stg_order_items') }}
group by product_id
```

### 8.7 Dimension: `dbt/models/marts/dim_geography.sql`

```sql
select distinct
    geography_key,
    market,
    order_region,
    order_country
from {{ ref('stg_order_items') }}
```

### 8.8 Dimension: `dbt/models/marts/dim_shipping.sql`

```sql
select
    shipping_mode,
    penalty_pct
from {{ ref('shipping_penalty') }}
```

### 8.9 Dimension: `dbt/models/marts/dim_date.sql`

Dynamic calendar: min/max order date come from staging, then a daily
sequence is generated. No hardcoded years, so the calendar grows
automatically with each monthly load. `year_month` is the display
label (for example `Jan 2015`); `year_month_no` is its sort key.

```sql
with bounds as (

    select
        min(order_date) as start_date,
        max(order_date) as end_date
    from {{ ref('stg_order_items') }}

),

days as (

    select explode(sequence(start_date, end_date, interval 1 day)) as date
    from bounds

)

select
    date,
    year(date) as year,
    month(date) as month_no,
    date_format(date, 'MMM yyyy') as year_month,
    year(date) * 100 + month(date) as year_month_no
from days
```

Expected `dim_date` rows: 243 after partition 1, 486 after
partition 2, 731 after partition 3, 1,127 at full load
(2015-01-01 to 2018-01-31).

### 8.10 Schema tests: `dbt/models/marts/schema.yml`

15 tests: fact key unique/not-null, fact-to-dimension relationships,
accepted late-flag values, dimension keys unique/not-null.

```yaml
version: 2

models:
  - name: fact_order_items
    description: One row per order line.
    columns:
      - name: order_item_id
        data_tests:
          - unique
          - not_null
      - name: customer_id
        data_tests:
          - relationships:
              arguments:
                to: ref('dim_customer')
                field: customer_id
      - name: product_id
        data_tests:
          - relationships:
              arguments:
                to: ref('dim_product')
                field: product_id
      - name: geography_key
        data_tests:
          - relationships:
              arguments:
                to: ref('dim_geography')
                field: geography_key
      - name: shipping_mode
        data_tests:
          - relationships:
              arguments:
                to: ref('dim_shipping')
                field: shipping_mode
      - name: late_delivery_flag
        data_tests:
          - accepted_values:
              arguments:
                values: [0, 1]
                quote: false

  - name: dim_customer
    description: Latest known attributes per customer.
    columns:
      - name: customer_id
        data_tests:
          - unique
          - not_null

  - name: dim_product
    description: One row per product.
    columns:
      - name: product_id
        data_tests:
          - unique
          - not_null

  - name: dim_geography
    description: One row per market, region and country.
    columns:
      - name: geography_key
        data_tests:
          - unique
          - not_null

  - name: dim_date
    description: Dynamic calendar from min to max order date.
    columns:
      - name: date
        data_tests:
          - unique
          - not_null

  - name: dim_shipping
    description: Shipping mode with invented penalty percentage.
```

### 8.11 Reconciliation test: `dbt/tests/assert_totals_match_source.sql`

The 16th test. A dbt singular test fails if it returns any row.
This returns a row only when raw and fact disagree on row count or
net sales (tolerance 1 for rounding).

```sql
-- Fails if the fact lost or duplicated rows or money vs raw.

with raw_totals as (

    select
        count(*) as row_count,
        sum(cast(net_sales as decimal(14, 2))) as net_sales_total
    from {{ source('raw', 'order_items') }}

),

fact_totals as (

    select
        count(*) as row_count,
        sum(net_sales) as net_sales_total
    from {{ ref('fact_order_items') }}

)

select
    raw_totals.row_count as raw_rows,
    fact_totals.row_count as fact_rows,
    raw_totals.net_sales_total as raw_net_sales,
    fact_totals.net_sales_total as fact_net_sales
from raw_totals
cross join fact_totals
where raw_totals.row_count <> fact_totals.row_count
   or abs(raw_totals.net_sales_total - fact_totals.net_sales_total) > 1
```

---

## 9. Phase 6 — First load and partition test

Repeat this flow per partition/month. Only the filename changes.

### Step 1 — Move one raw file into incoming

```bash
mv data/waiting/DataCoSupplyChainDataset_Aug_2015.csv data/incoming/
```

### Step 2 — Prepare it

```bash
uv run python src/prepare.py
```

Expected for partition 1: `41602 rows`, output
`data/ready_to_upload/order_items_Aug_2015.csv`, raw file archived,
filename added to `data/completed_files.txt`, `incoming/` empty.

Check state:

```bash
ls data/incoming
ls data/ready_to_upload
ls data/archived_raw
cat data/completed_files.txt
```

### Step 3 — Upload cleaned file to Databricks volume

Databricks → Catalog → `supply_chain_dbt_databricks` → `raw` →
`files` volume → Upload → select
`data/ready_to_upload/order_items_Aug_2015.csv`.
Keep earlier cleaned files in the volume; do not delete them.

### Step 4 — Load raw table

First partition: run the `CREATE OR REPLACE TABLE` statement from
Section 6.4. Later partitions: run the MERGE template with the new
filename.

### Step 5 — dbt build

```bash
set -a
```

```bash
source .env
```

```bash
set +a
```

```bash
uv run dbt build --project-dir dbt --profiles-dir dbt
```

Expected every run: **PASS=24 WARN=0 ERROR=0**
(1 seed, 1 staging view, 1 incremental fact, 5 dimensions, 16 tests).

### Step 6 — Verify counts in Databricks SQL

```sql
SELECT COUNT(*) FROM supply_chain_dbt_databricks.raw.order_items;
SELECT COUNT(*) FROM supply_chain_dbt_databricks.supply_chain.fact_order_items;
SELECT COUNT(*) FROM supply_chain_dbt_databricks.supply_chain.dim_customer;
SELECT COUNT(*) FROM supply_chain_dbt_databricks.supply_chain.dim_product;
SELECT COUNT(*) FROM supply_chain_dbt_databricks.supply_chain.dim_geography;
SELECT COUNT(*) FROM supply_chain_dbt_databricks.supply_chain.dim_shipping;
SELECT COUNT(*) FROM supply_chain_dbt_databricks.supply_chain.dim_date;
```

Expected cumulative raw = fact counts:

| After partition | Raw / fact rows | dim_date rows |
|---|---:|---:|
| 1 Aug_2015 | 41,602 | 243 |
| 2 Apr_2016 | 83,168 | 486 |
| 3 Dec_2016 | 125,200 | 731 |
| 4 Aug_2017 | 166,773 | 974 |
| 5 Jan_2018 | 180,519 | 1,127 |

Verified after partition 1: dim_customer 8,370, dim_product 54,
dim_geography 47, dim_shipping 4, dim_date 243.

### Idempotency check

Rerun the same MERGE and `dbt build` for an already-loaded month.
Counts must not change. This proves merge keys prevent duplicates.

### dbt docs and lineage

```bash
uv run dbt docs generate --project-dir dbt --profiles-dir dbt
```

```bash
uv run dbt docs serve --project-dir dbt --profiles-dir dbt
```

Open the localhost address printed in terminal, open the lineage
graph, and confirm nodes: `raw.order_items`, `shipping_penalty`,
`stg_order_items`, `fact_order_items`, all five dimensions and
`assert_totals_match_source`. Stop the server with Ctrl+C.

---

## 10. Phase 7 — CI with GitHub Actions

`.github/workflows/ci.yml` checks the dbt project parses on every
push and pull request. Dummy environment values are used because
`dbt parse` does not connect to Databricks, so no real secret is
stored in GitHub. Dependencies install with uv, matching local setup.

```yaml
name: dbt-ci

on:
  push:
  pull_request:

jobs:
  parse:
    runs-on: ubuntu-latest
    env:
      DATABRICKS_HOST: dummy
      DATABRICKS_HTTP_PATH: dummy
      DATABRICKS_TOKEN: dummy
    steps:
      - name: Check out code
        uses: actions/checkout@v4

      - name: Install uv
        uses: astral-sh/setup-uv@v5

      - name: Install project dependencies
        run: uv sync

      - name: Copy example profile
        run: cp dbt/profiles.example.yml dbt/profiles.yml

      - name: Check dbt project parses
        run: uv run dbt parse --project-dir dbt --profiles-dir dbt
```

What CI catches: broken `ref()`/`source()` names, invalid YAML,
missing model files. What it does not do: connect to Databricks or
run models/tests against real data.

Test the same command locally before pushing:

```bash
uv run dbt parse --project-dir dbt --profiles-dir dbt
```

---

## 11. Phase 8 — Power BI report

### 11.1 Connection design

- **Import mode** against Databricks: warehouse queried only on refresh.
- Host and HTTP path are report **parameters**
  (`DatabricksHost`, `DatabricksHttpPath`) with placeholder values in
  files; set real values locally in Power BI Desktop.
- Token is entered only in Power BI credential prompts. It is never
  stored in report files.
- **Manual refresh only.** No scheduled refresh.
- Publish to one portfolio workspace, for example
  `Data Engineering Portfolio`, with a per-project folder such as
  `P2 - Supply Chain dbt Databricks`.

Each table query follows this Power Query pattern:

```powerquery
let
    Source = Databricks.Catalogs(
        DatabricksHost,
        DatabricksHttpPath,
        [Catalog = null, Database = null, EnableAutomaticProxyDiscovery = null]
    ),
    Catalog = Source{[Name = "supply_chain_dbt_databricks", Kind = "Database"]}[Data],
    Schema = Catalog{[Name = "supply_chain", Kind = "Schema"]}[Data],
    TableData = Schema{[Name = "fact_order_items", Kind = "Table"]}[Data]
in
    TableData
```

Repeat for `dim_customer`, `dim_product`, `dim_geography`,
`dim_date`, `dim_shipping`, changing only the table name.

Alternatively in Power BI Desktop: **Get Data → Databricks**, enter
host and HTTP path, choose **Import**, authenticate with Personal
Access Token, privacy level **Organizational**, select the six tables
from `supply_chain_dbt_databricks.supply_chain`.

### 11.2 Relationships

Single-direction, dimension (one) to fact (many):

| From | To |
|---|---|
| `dim_date[date]` | `fact_order_items[order_date]` |
| `dim_customer[customer_id]` | `fact_order_items[customer_id]` |
| `dim_product[product_id]` | `fact_order_items[product_id]` |
| `dim_geography[geography_key]` | `fact_order_items[geography_key]` |
| `dim_shipping[shipping_mode]` | `fact_order_items[shipping_mode]` |

Mark `dim_date` as the date table. Sort `year_month` by
`year_month_no`.

### 11.3 DAX measures

Create measures in a `_Measures` table.

```dax
Net Sales = SUM ( fact_order_items[net_sales] )
```

```dax
Gross Sales = SUM ( fact_order_items[gross_sales] )
```

```dax
Discount = SUM ( fact_order_items[discount] )
```

```dax
Discount % = DIVIDE ( [Discount], [Gross Sales] )
```

```dax
Profit = SUM ( fact_order_items[profit] )
```

```dax
Profit Margin % = DIVIDE ( [Profit], [Net Sales] )
```

```dax
Orders = DISTINCTCOUNT ( fact_order_items[order_id] )
```

```dax
Order Lines = COUNTROWS ( fact_order_items )
```

```dax
Units = SUM ( fact_order_items[quantity] )
```

```dax
Customers = DISTINCTCOUNT ( fact_order_items[customer_id] )
```

```dax
Avg Order Value = DIVIDE ( [Net Sales], [Orders] )
```

```dax
Late Lines =
CALCULATE (
    [Order Lines],
    KEEPFILTERS ( fact_order_items[late_delivery_flag] = 1 )
)
```

```dax
Late Delivery Rate % = DIVIDE ( [Late Lines], [Order Lines] )
```

```dax
On-Time Rate % = 1 - [Late Delivery Rate %]
```

```dax
Late Orders =
CALCULATE (
    [Orders],
    KEEPFILTERS ( fact_order_items[late_delivery_flag] = 1 )
)
```

```dax
Sales at Risk =
CALCULATE (
    [Net Sales],
    KEEPFILTERS ( fact_order_items[late_delivery_flag] = 1 )
)
```

```dax
Sales at Risk % = DIVIDE ( [Sales at Risk], [Net Sales] )
```

```dax
Estimated Penalty =
SUMX (
    dim_shipping,
    dim_shipping[penalty_pct] * [Sales at Risk]
)
```

```dax
Avg Delay Days = AVERAGE ( fact_order_items[delay_days] )
```

```dax
Avg Actual Days = AVERAGE ( fact_order_items[days_actual] )
```

```dax
Avg Scheduled Days = AVERAGE ( fact_order_items[days_scheduled] )
```

```dax
Cancelled Lines =
CALCULATE (
    [Order Lines],
    KEEPFILTERS ( fact_order_items[delivery_status] = "Shipping canceled" )
)
```

```dax
Cancel Rate % = DIVIDE ( [Cancelled Lines], [Order Lines] )
```

```dax
Loss Lines =
CALCULATE (
    [Order Lines],
    KEEPFILTERS ( fact_order_items[profit] < 0 )
)
```

```dax
Loss Amount =
- CALCULATE (
    [Profit],
    KEEPFILTERS ( fact_order_items[profit] < 0 )
)
```

```dax
Net Sales PY =
CALCULATE (
    [Net Sales],
    SAMEPERIODLASTYEAR ( dim_date[date] )
)
```

```dax
YoY Growth % = DIVIDE ( [Net Sales] - [Net Sales PY], [Net Sales PY] )
```

```dax
Net Sales YTD = TOTALYTD ( [Net Sales], dim_date[date] )
```

```dax
Fact Rows = COUNTROWS ( fact_order_items )
```

```dax
Data Through = MAX ( fact_order_items[order_date] )
```

```dax
Product Count = DISTINCTCOUNT ( fact_order_items[product_id] )
```

Format percentages as %, money measures as whole numbers with
thousands separators, `Data Through` as date.

### 11.4 Theme: `powerbi/theme.json`

```json
{
  "name": "Portfolio",
  "dataColors": [
    "#1F4E79",
    "#2E86AB",
    "#F18F01",
    "#2E7D32",
    "#C62828",
    "#6C757D"
  ],
  "background": "#FFFFFF",
  "foreground": "#1B1B1B",
  "tableAccent": "#1F4E79",
  "textClasses": {
    "title": {
      "fontFace": "Segoe UI Semibold",
      "fontSize": 12
    },
    "label": {
      "fontFace": "Segoe UI",
      "fontSize": 10
    },
    "callout": {
      "fontFace": "Segoe UI Semibold",
      "fontSize": 24
    }
  }
}
```

Apply in Power BI Desktop: **View → Themes → Browse for themes** →
select `theme.json`.

### 11.5 Report design standard

Canvas 16:9, **1280 × 720**. Pages filled edge to edge, 12px margins.

Every page:

- Title as a navy banner card with subtitle, not plain text.
- Year and Market dropdown slicers, synced across pages.
  Keep both inner dropdown border and outer slicer border with
  spacing: increase slicer height about 12px so borders do not merge.
- Six KPI cards where applicable.
- KPI card standard: size about 236 × 96px, title on with measure
  name, 12pt navy `#1F4E79` bold Segoe UI Semibold, left aligned;
  callout value 24pt below title; category label off; white
  background; border `#E0E4E8`, radius 8.
- Chart subtitles off to avoid duplicate titles.
- Heading text inset: about 16px left/right, 8px top/bottom inside banner.

Pages:

| # | Page | Main content |
|---|---|---|
| 1 | Home Dashboard | KPI strip, sales/profit trend, late rate by mode, key insights, 9 navigation buttons |
| 2 | Executive Overview | Trend, market treemap, delivery donut, Top 15 countries, year matrix |
| 3 | Delivery Performance | Late by mode, actual vs scheduled, gauge, trend, region × mode matrix, worst countries |
| 4 | Money at Risk | Top countries by sales at risk, penalty by mode, risk trend, region table, penalty note |
| 5 | Products and Profit | Category profit, department treemap, discount/margin scatter, Top 20 products, loss by category |
| 6 | Customers | Segment donut, Top states, AOV trend, Top 20 customers, segment matrix |
| 7 | Geography and Markets | Market bars, region treemap, Top countries, region × year matrix, country table |
| 8 | Discount and Profitability | Discount % by category, margin by department, scatter, waterfall, loss table |
| 9 | Operations and Order Status | Status donut, payment bars, delay distribution, orders/cancel trend, status table |
| 10 | Data Quality and Definitions | Coverage KPIs, definitions, refresh flow, limitations |

Hidden drill-through pages: **Country Detail** (`order_country`),
**Product Detail** (`product_name`), **Customer Detail**
(`customer_id`). Right-click a value → Drill through.

Navigation:

- Home navigation buttons: native buttons or labelled shapes,
  page name 14–16pt bold white, action **Page navigation** to target page.
- Back button on every page except Home, placed just before title
  banner: Insert → Buttons → Back, rounded rectangle, radius 8px,
  icon size about 18px, text `Back` 12pt bold white, navy fill.
  - Main pages 2–10: Action **Page navigation → Home Dashboard**.
  - Drill-through pages: Action **Back** (returns to source page).
- Default opening page is the page active when saved/published.
  Select Home Dashboard, clear slicers to All, save, then publish.

### 11.6 Publish and Service refresh

1. In Desktop: set parameters, refresh, enter token in credential
   prompt, privacy **Organizational**.
2. Clear Year/Market slicers to All. Select Home Dashboard. Save.
3. **Publish** to workspace `Data Engineering Portfolio`.
4. In Service, move report and semantic model into project folder.
5. Semantic model → Settings → **Data source credentials** →
   Edit credentials:
   - Authentication method: **Key** (this is where the Databricks
     Personal Access Token goes in Service)
   - Key: paste token
   - Privacy level: **Organizational**
   - DirectQuery checkbox: unchecked
6. Do not configure scheduled refresh.
7. After each monthly dbt load: semantic model → **Refresh now**.
   Service connects directly to Databricks with stored credentials;
   no gateway and no data files on Windows are needed.

> Edits made in Power BI Service live only in the Service copy.
> Republishing from Desktop can overwrite them. Apply the same
> formatting in Desktop before republishing, or download a backup.

---

## 12. Phase 9 — Documentation, screenshots and README

Folder convention:

```text
docs/
  lineage.png
  powerbi-screenshots/
    page01-home-dashboard.png
    page02-executive-overview.png
    page03-delivery-performance.png
    page04-money-at-risk.png
    page05-products-and-profit.png
    page06-customers.png
    page07-geography-and-markets.png
    page08-discount-and-profitability.png
    page09-operations-and-order-status.png
    page10-data-quality-and-definitions.png
```

Screenshot guidance:

- Capture real Power BI Service pages at high resolution so text
  stays sharp after zooming.
- Keep the same filenames when replacing screenshots; README links
  then never break.
- Check screenshots for tokens, account IDs and private URLs before commit.

README must include: client problem, architecture, tech stack with
documentation links, data source and credit, warehouse design,
incremental runbook, partition test table, Power BI pages, setup,
security notes, limitations, lineage image, author GitHub link.

---

## 13. Verification checklist and expected figures

### Build checklist

- [ ] `uv run dbt debug --project-dir dbt --profiles-dir dbt` passes
- [ ] `uv run dbt build --project-dir dbt --profiles-dir dbt` → PASS=24
- [ ] Raw count = fact count after every partition
- [ ] Rerunning a month does not change counts
- [ ] `uv run dbt parse --project-dir dbt --profiles-dir dbt` passes (CI command)
- [ ] dbt docs lineage shows source → staging → fact/dimensions
- [ ] Power BI refresh works in Desktop and Service
- [ ] Report opens on Home Dashboard with slicers set to All
- [ ] No secrets in `git status` file list

### Full-load check figures

| Model | Rows |
|---|---:|
| fact_order_items | 180,519 |
| dim_customer | 20,652 |
| dim_product | 118 |
| dim_geography | 167 |
| dim_date | 1,127 |
| dim_shipping | 4 |

| Metric | Value |
|---|---:|
| Net sales | 33,054,402.04 |
| Gross sales | 36,784,734.31 |
| Discount | 3,730,378.40 |
| Profit | 3,966,902.97 |
| Profit margin | about 12.0% |
| Orders | 65,752 |
| Late line rate | 54.8% |
| Sales on late lines | 18,082,555.11 |
| Average delay | 0.57 days |
| Late rate Standard / Same Day / Second / First | 38.1% / 45.7% / 76.6% / 95.3% |

Partitions 1–3 reference point: net sales 22,145,540,
profit 2,628,976, margin 11.9%.

---

## 14. Troubleshooting

| Problem | Cause and fix |
|---|---|
| `No dbt_project.yml found` | dbt run from root without flags. Use `uv run dbt build --project-dir dbt --profiles-dir dbt` |
| `dbt debug` fails | Load `.env` again; host must have no `https://`; check token expiry and HTTP path |
| Relation `raw.order_items` not found | Run initial raw load; check catalog in `profiles.yml` is `supply_chain_dbt_databricks` |
| Raw count wrong | Re-upload cleaned file; keep `multiLine` and `escape` options in `read_files` |
| `prepare.py` says already completed | Filename is in `completed_files.txt`. This protection is intentional; only remove the log line for a deliberate rerun test |
| `prepare.py` refuses incoming folder | Exactly one CSV must be in `data/incoming/` |
| Incremental run duplicates rows | Merge key must be `order_item_id` at raw and fact level; check unique test, then full-refresh if needed: `uv run dbt run --full-refresh --project-dir dbt --profiles-dir dbt` |
| Power BI Service credential test fails | Authentication method must be **Key** with the Databricks token, privacy **Organizational**, DirectQuery unchecked. OAuth2 fails for this setup |
| Report opens on wrong page | Default page is the active page at save/publish. Select Home, clear slicers, save in Service and Desktop |
| KPI card value clipped | Card height about 96px, title 12pt, callout 24pt, category label off |
| Slicer borders merge at bottom | Increase slicer height about 12px on each page; slicer sync copies selection, not size |
| Free Edition quota reached | Wait for reset; avoid repeated full refreshes; keep manual refresh only |

---

## 15. Phasewise Git commits and GitHub push

Commit in phases so history tells the project story. Before every
commit, read `git status --short` and confirm no `.env`,
`profiles.yml`, `data/`, `.venv/`, `target/`, `logs/` or report
binaries are listed.

Secret scan before first push (Databricks tokens start with `dapi`):

```bash
grep -R "dapi" --exclude-dir=.venv --exclude-dir=.git --exclude-dir=data .
```

Expected: no output. Any hit means stop, remove the secret, and
revoke/rotate the token if it was ever committed.

### Phase commits

Run each block separately. Adjust file lists if a phase is already committed.

**Commit 1 — project setup**

```bash
git status --short
git add .gitignore pyproject.toml uv.lock .python-version
git commit -m "Set up uv project for supply chain warehouse"
```

**Commit 2 — data preparation and incremental loading**

```bash
git status --short
git add src/prepare.py src/split_dataset.py sql/merge_raw_order_items.sql
git commit -m "Add monthly data preparation with PII removal and raw merge"
```

**Commit 3 — dbt configuration**

```bash
git status --short
git add dbt/dbt_project.yml dbt/profiles.example.yml
git commit -m "Configure dbt project for Databricks catalog"
```

**Commit 4 — dbt models, seed and tests**

```bash
git status --short
git add dbt/models dbt/seeds dbt/tests
git commit -m "Add staging, star schema marts, seed and data tests"
```

**Commit 5 — CI**

```bash
git status --short
git add .github/workflows/ci.yml
git commit -m "Add GitHub Actions dbt parse CI"
```

**Commit 6 — Power BI theme and report assets**

```bash
git status --short
git add powerbi/theme.json
git commit -m "Add Power BI portfolio theme"
```

If report PBIP files are kept in the repo, add them only after
checking parameters contain placeholders, not real host/path values:

```bash
git status --short
git add powerbi
git commit -m "Add Power BI report project files"
```

**Commit 7 — documentation and screenshots**

```bash
git status --short
git add README.md docs/lineage.png docs/powerbi-screenshots
git commit -m "Add README, lineage and Power BI screenshots"
```

**Commit 8 — project documentation**

```bash
git status --short
git add PROJECT_DOCUMENTATION.md
git commit -m "Add complete project rebuild documentation"
```

Review history:

```bash
git log --oneline
git status --short
```

Expected: clean working tree, one commit per phase.

### Create GitHub repository and push

Option A — GitHub CLI:

```bash
gh repo create supply-chain-dbt-databricks --public --source=. --push
```

Option B — create an empty repository named
`supply-chain-dbt-databricks` on GitHub first (no README, no
.gitignore, no licence), then:

```bash
git remote add origin https://github.com/shubhamthakur9771/supply-chain-dbt-databricks.git
git branch -M main
git push -u origin main
```

After pushing:

1. Open the repository and confirm README renders, badges link to
   official docs, lineage image shows.
2. Confirm GitHub Actions CI run is green.
3. Enable secret scanning / push protection in repository settings.
4. Confirm no data files, `.env` or `profiles.yml` exist in the repo.

### Later changes

Keep the same habit for every future change:

```bash
git status --short
git add <only-files-for-this-change>
git commit -m "Describe the change clearly"
git push
```

---

<div align="center">

**Happy Coding! 💻✨**

*Built with ❤️ by [Shubham Kumar](https://github.com/shubhamthakur9771?tab=repositories)*

</div>
