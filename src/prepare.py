"""Prepare the one monthly CSV in data/incoming for upload to Databricks.

Removes personal data, renames columns and parses dates.
Cleaned file goes to data/ready_to_upload.
Raw file is archived to data/archived_raw.
Completed filenames are tracked in data/completed_files.txt,
so the same file is never prepared twice.
"""
import sys
from pathlib import Path

import pandas as pd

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

# Find the one file waiting to be processed
incoming_files = sorted(Path("data/incoming").glob("*.csv"))

if len(incoming_files) != 1:
    print("Put exactly one CSV file in data/incoming and run again.")
    sys.exit(1)

input_path = incoming_files[0]

# Check this filename was not already completed
completed_log_path = Path("data/completed_files.txt")
completed_file_names = []

if completed_log_path.exists():
    completed_file_names = completed_log_path.read_text().splitlines()

if input_path.name in completed_file_names:
    print(input_path.name, "is already completed. Stopping.")
    sys.exit(1)

output_file_name = input_path.name.replace("DataCoSupplyChainDataset", "order_items")
output_path = Path("data/ready_to_upload") / output_file_name

# Only these columns are read, so names, email, password and street never leave this step
raw_columns = list(COLS)

df = pd.read_csv(input_path, encoding="latin-1", usecols=raw_columns)

df = df.rename(columns=COLS)

clean_columns = list(COLS.values())
df = df[clean_columns]

for column in ["order_ts", "shipping_ts"]:
    df[column] = pd.to_datetime(df[column], format="%m/%d/%Y %H:%M")

output_path.parent.mkdir(parents=True, exist_ok=True)
df.to_csv(output_path, index=False, encoding="utf-8", date_format="%Y-%m-%d %H:%M:%S")

row_count = len(df)
order_count = df["order_id"].nunique()
first_order_date = df["order_ts"].min()
last_order_date = df["order_ts"].max()

print(row_count, "rows,", order_count, "orders,", first_order_date, "to", last_order_date)

# Record filename as completed, then archive the raw file
with completed_log_path.open("a") as log_file:
    log_file.write(input_path.name + "\n")

archived_path = Path("data/archived_raw") / input_path.name
archived_path.parent.mkdir(parents=True, exist_ok=True)
input_path.rename(archived_path)

print("Cleaned file ready to upload:", output_path)
print("Raw file archived to:", archived_path)

# # Last partition load test - Jan_2018
# # Do this whenever I want to check incremental load + Power BI Service refresh again.
# # Expected prepare rows: 13746
# # Expected cumulative raw/fact rows: 180519
# # Expected dbt build: PASS=24 WARN=0 ERROR=0
# # Expected final Net Sales: about 33.05M
# # Expected Data Through: 31 Jan 2018

# # Step 1 - Mac terminal, project root
# mv data/waiting/DataCoSupplyChainDataset_Jan_2018.csv data/incoming/

# # Step 2 - Prepare cleaned file
# uv run python src/prepare.py

# # Step 3 - Upload cleaned file to Databricks volume
# # File: data/ready_to_upload/order_items_Jan_2018.csv
# # Volume: supply_chain_dbt_databricks.raw.files

# # Step 4 - Databricks SQL editor
# # Run sql/merge_raw_order_items.sql template
# # Change filename in volume path to: order_items_Jan_2018.csv

# # Step 5 - Mac terminal, load env
# set -a
# source .env
# set +a

# # Step 6 - dbt build
# uv run dbt build --project-dir dbt --profiles-dir dbt

# # Step 7 - Power BI Service
# # Semantic model -> Refresh now
# # Wait for refresh success

# # Step 8 - Verify report
# # Open report, it should open Home Dashboard
# # Year = All
# # Market = All
# # Net Sales about 33.05M
# # Data Quality page Fact Rows = 180519
# # Data Through = 31 Jan 2018