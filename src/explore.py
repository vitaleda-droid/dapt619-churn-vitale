"""Part 2: what drives churn? Run from the repo root:  python src/explore.py"""
import polars as pl
from cleaning import clean, load_raw

df = clean(load_raw())

# step 1: churn rate by contract type (number of customers and churn rate per contract type)
by_contract = (
    df.group_by("contract_type")
    .agg(customers=pl.len(), churn_rate=pl.col("churn").mean().round(3))
    .sort("churn_rate", descending=True)
)
print("Churn rate by contract type")
print(by_contract)

# step 2: my question: among month-to-month customers, does churn fall as tenure grows,
#         and is the first year the riskiest? (contract x tenure band)
tenure_band = (
    pl.when(pl.col("tenure_months") < 12).then(pl.lit("0-11 months"))
    .when(pl.col("tenure_months") < 24).then(pl.lit("12-23 months"))
    .when(pl.col("tenure_months") < 48).then(pl.lit("24-47 months"))
    .otherwise(pl.lit("48+ months"))
    .alias("tenure_band")
)
by_tenure = (
    df.filter(pl.col("contract_type") == "Month-to-month")
    .with_columns(tenure_band)
    .group_by("tenure_band")
    .agg(customers=pl.len(), churn_rate=pl.col("churn").mean().round(3))
    .sort("tenure_band")
)
print("\nMonth-to-month customers: churn rate by tenure band")
print(by_tenure)

# step 3: the step 1 query as a lazy query. Polars only builds a plan here; nothing is read until .collect()
#         (the raw file still has "month-to-month" in lowercase, so the lazy query fixes that label too)
q = (
    pl.scan_csv("data/raw/churn_raw.csv")
    .unique(subset="customer_id", keep="first")
    .with_columns(pl.col("contract_type").str.replace("^month-to-month$", "Month-to-month"))
    .group_by("contract_type")
    .agg(customers=pl.len(), churn_rate=pl.col("churn").mean().round(3))
    .sort("churn_rate", descending=True)
)
print("\nLazy query plan")
print(q.explain())
print(q.collect())
