-- Monthly incremental load into the raw table.
-- Before running, change only the filename below to the new month,
-- for example order_items_Apr_2016.csv
-- Existing order_item_id rows are updated, new rows are inserted.
-- History already in the raw table is never deleted.

MERGE INTO supply_chain_dbt_databricks.raw.order_items AS target
USING (
    SELECT *
    FROM read_files(
        '/Volumes/supply_chain_dbt_databricks/raw/files/order_items_Mon_year.csv',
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