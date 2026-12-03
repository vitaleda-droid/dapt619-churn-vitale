"""What should the raw data look like? Run from the repo root:  pytest -v tests/test_raw_data.py

These tests describe the data the billing team *should* send us. On the raw file, several of them fail
on purpose: each failure is one row in the data issues table in README.md.
"""
import polars as pl
import pytest
from cleaning import load_raw

EXPECTED_LABELS = {
    "gender": {"Male", "Female"},
    "contract_type": {"Month-to-month", "One year", "Two year"},
    "payment_method": {"Electronic check", "Mailed check", "Bank transfer", "Credit card"},
    "paperless_billing": {"Yes", "No"},
    "internet_service": {"DSL", "Fiber optic", "No"},
    "phone_service": {"Yes", "No"},
    "online_security": {"Yes", "No", "No internet service"},
    "tech_support": {"Yes", "No", "No internet service"},
}


@pytest.fixture(scope="module")
def raw():
    return load_raw()


# example 1: a test that passes
def test_churn_is_binary(raw):
    assert set(raw["churn"].unique()) <= {0, 1}


# example 2: a test that fails, and says how badly in its message
def test_customer_id_unique(raw):
    n = raw["customer_id"].is_duplicated().sum()
    assert n == 0, f"{n} rows share a customer_id"


# step 1: ages are plausible (customers must be adults)
def test_age_is_adult(raw):
    bad = raw.filter((pl.col("age") < 18) | (pl.col("age") > 100)).height
    assert bad == 0, f"{bad} rows have an age outside 18-100"


# step 2: charges make sense
def test_monthly_charges_positive(raw):
    bad = (raw["monthly_charges"] <= 0).sum()
    assert bad == 0, f"{bad} rows have monthly_charges <= 0"


def test_total_charges_not_missing(raw):
    n = raw["total_charges"].null_count()
    assert n == 0, f"{n} rows have no total_charges"


# step 3: category columns only contain the labels we expect
@pytest.mark.parametrize("col", list(EXPECTED_LABELS))
def test_category_labels(raw, col):
    unexpected = set(raw[col].unique()) - EXPECTED_LABELS[col]
    n = raw.filter(pl.col(col).is_in(list(unexpected))).height
    assert not unexpected, f"{n} rows have unexpected {col} labels: {sorted(unexpected)}"


# step 4: my own ideas
def test_cancellation_reason_only_for_churners(raw):
    # a cancellation reason is only recorded after a customer leaves, so it must not be used to predict churn
    known_after_churn = raw.filter(pl.col("cancellation_reason").is_not_null())["churn"].unique().to_list()
    assert known_after_churn != [1], "cancellation_reason is filled in only for churners: it leaks the target"


def test_total_charges_match_tenure(raw):
    # total_charges should be roughly tenure x monthly charge (allowing for price changes)
    df = raw.filter((pl.col("tenure_months") > 0) & (pl.col("monthly_charges") > 0))
    ratio = df["total_charges"] / (df["tenure_months"] * df["monthly_charges"])
    bad = ((ratio < 0.8) | (ratio > 1.2)).sum()
    assert bad == 0, f"{bad} rows have total_charges far from tenure x monthly_charges"
