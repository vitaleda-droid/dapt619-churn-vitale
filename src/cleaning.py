import polars as pl


def load_raw(path="data/raw/churn_raw.csv"):
    return pl.read_csv(path)


def clean(df: pl.DataFrame) -> pl.DataFrame:
    """Return a cleaned copy of the raw data. Never modify the raw file.

    One step per row of the data issues table in README.md.
    """
    return (
        df
        # 1. exact duplicate rows (same customer twice): keep one copy
        .unique(subset="customer_id", keep="first", maintain_order=True)
        .with_columns(
            # 2. age 0 is not a real customer age: treat it as missing (filled in later by train.py)
            pl.when(pl.col("age") >= 18).then(pl.col("age")).otherwise(None).alias("age"),
            # 3. lowercase "month-to-month": same contract, different spelling
            pl.col("contract_type").str.replace("^month-to-month$", "Month-to-month"),
            # 4. "Electronic check " has a trailing space
            pl.col("payment_method").str.strip_chars(),
            # 5. negative monthly charges: total_charges matches tenure x |monthly|, so the sign is a typo
            pl.col("monthly_charges").abs(),
            # 6. total_charges is missing only for tenure 0 customers, who have not been billed yet
            pl.col("total_charges").fill_null(0.0),
        )
        # 7. cancellation_reason is only known after a customer churns: drop it to avoid target leakage
        .drop("cancellation_reason")
    )
