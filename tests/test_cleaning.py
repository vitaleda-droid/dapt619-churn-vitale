"""Tests for clean(). Run from the repo root:  pytest -v tests/test_cleaning.py"""
import polars as pl
import pytest
from polars.testing import assert_frame_equal
from cleaning import clean


@pytest.fixture
def tiny():
    # a few hand-made rows that contain each problem found in the raw data
    return pl.DataFrame({
        "customer_id": ["A", "A", "B", "C"],
        "age": [40, 40, 0, 65],
        "contract_type": ["One year", "One year", "month-to-month", "Two year"],
        "payment_method": ["Credit card", "Credit card", "Electronic check ", "Mailed check"],
        "tenure_months": [10, 10, 0, 5],
        "monthly_charges": [50.0, 50.0, 70.0, -20.0],
        "total_charges": [500.0, 500.0, None, 100.0],
        "cancellation_reason": [None, None, "Price", None],
        "churn": [0, 0, 1, 0],
    })


def test_removes_duplicates(tiny):
    out = clean(tiny)
    assert out["customer_id"].to_list() == ["A", "B", "C"]


def test_age_zero_becomes_missing(tiny):
    assert clean(tiny)["age"].to_list() == [40, None, 65]


def test_fixes_category_labels(tiny):
    out = clean(tiny)
    assert out["contract_type"].to_list() == ["One year", "Month-to-month", "Two year"]
    assert out["payment_method"].to_list() == ["Credit card", "Electronic check", "Mailed check"]


def test_monthly_charges_positive(tiny):
    assert clean(tiny)["monthly_charges"].to_list() == [50.0, 70.0, 20.0]


def test_new_customer_total_charges_zero(tiny):
    assert clean(tiny)["total_charges"].to_list() == [500.0, 0.0, 100.0]


def test_drops_leaky_column(tiny):
    assert "cancellation_reason" not in clean(tiny).columns


def test_does_not_modify_input(tiny):
    before = tiny.clone()
    clean(tiny)  # result not needed here
    assert_frame_equal(tiny, before)
