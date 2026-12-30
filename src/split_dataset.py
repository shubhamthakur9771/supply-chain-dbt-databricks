"""Split the raw dataset into 5 date partitions for incremental load testing."""
import pandas as pd

PARTITIONS = [
    ("DataCoSupplyChainDataset_Aug_2015.csv", "2015-01-01", "2015-09-01"),
    ("DataCoSupplyChainDataset_Apr_2016.csv", "2015-09-01", "2016-05-01"),
    ("DataCoSupplyChainDataset_Dec_2016.csv", "2016-05-01", "2017-01-01"),
    ("DataCoSupplyChainDataset_Aug_2017.csv", "2017-01-01", "2017-09-01"),
    ("DataCoSupplyChainDataset_Jan_2018.csv", "2017-09-01", "2018-02-01"),
]

df = pd.read_csv("data/DataCoSupplyChainDataset.csv", encoding="latin-1")

df["order_date_parsed"] = pd.to_datetime(
    df["order date (DateOrders)"],
    format="%m/%d/%Y %H:%M",
)

total_rows = 0

for file_name, start_date, end_date in PARTITIONS:
    partition = df[
        (df["order_date_parsed"] >= start_date)
        & (df["order_date_parsed"] < end_date)
    ]

    partition = partition.drop(columns=["order_date_parsed"])

    output_path = "data/" + file_name
    partition.to_csv(output_path, index=False, encoding="latin-1")

    total_rows = total_rows + len(partition)
    print(file_name, len(partition), "rows")

print("Total", total_rows, "rows")