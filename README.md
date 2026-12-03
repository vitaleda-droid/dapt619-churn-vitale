# Customer churn: David Vitale

DAPT 619 · Fall 2026 homework. Instructions: `class-material/HW_instructions.md` in the course repo.

## How to run

```bash
git clone https://github.com/vitaleda-droid/dapt619-churn-vitale.git
cd dapt619-churn-vitale
conda create -n churn python=3.12 -y
conda activate churn
pip install -r requirements.txt
pytest -v
python src/app.py
```

Expected: the tests in `tests/test_raw_data.py` that check for the problems below **fail** on the raw file (one per issue); every test in `tests/test_cleaning.py` passes.

## 1. Data issues

| # | Problem | Rows affected | How you found it | What you did about it, and why |
|---|---|---|---|---|
| 1 | Exact duplicate rows | 40 (20 customers twice) | `test_customer_id_unique` | |
| 2 | Age is 0 | 35 | `test_age_is_adult` | |
| 3 | Lowercase `month-to-month` | 40 | `test_category_labels[contract_type]` | |
| 4 | `"Electronic check "` has a trailing space | 31 | `test_category_labels[payment_method]` | |
| 5 | Negative monthly charges | 4 | `test_monthly_charges_positive` | |
| 6 | Missing total charges | 42 | `test_total_charges_not_missing` | |
| 7 | `cancellation_reason` is only filled in for churners | 877 | `test_cancellation_reason_only_for_churners` | |

Final `pytest -v` output (failure tracebacks left out):

```
============================= test session starts =============================
platform win32 -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0 -- C:\Users\davit\miniconda3\envs\churn\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\davit\Dev\dapt619-churn-vitale
configfile: pyproject.toml
plugins: anyio-4.16.0
collecting ... collected 22 items

tests/test_cleaning.py::test_removes_duplicates PASSED                   [  4%]
tests/test_cleaning.py::test_age_zero_becomes_missing PASSED             [  9%]
tests/test_cleaning.py::test_fixes_category_labels PASSED                [ 13%]
tests/test_cleaning.py::test_monthly_charges_positive PASSED             [ 18%]
tests/test_cleaning.py::test_new_customer_total_charges_zero PASSED      [ 22%]
tests/test_cleaning.py::test_drops_leaky_column PASSED                   [ 27%]
tests/test_cleaning.py::test_does_not_modify_input PASSED                [ 31%]
tests/test_raw_data.py::test_churn_is_binary PASSED                      [ 36%]
tests/test_raw_data.py::test_customer_id_unique FAILED                   [ 40%]
tests/test_raw_data.py::test_age_is_adult FAILED                         [ 45%]
tests/test_raw_data.py::test_monthly_charges_positive FAILED             [ 50%]
tests/test_raw_data.py::test_total_charges_not_missing FAILED            [ 54%]
tests/test_raw_data.py::test_category_labels[gender] PASSED              [ 59%]
tests/test_raw_data.py::test_category_labels[contract_type] FAILED       [ 63%]
tests/test_raw_data.py::test_category_labels[payment_method] FAILED      [ 68%]
tests/test_raw_data.py::test_category_labels[paperless_billing] PASSED   [ 72%]
tests/test_raw_data.py::test_category_labels[internet_service] PASSED    [ 77%]
tests/test_raw_data.py::test_category_labels[phone_service] PASSED       [ 81%]
tests/test_raw_data.py::test_category_labels[online_security] PASSED     [ 86%]
tests/test_raw_data.py::test_category_labels[tech_support] PASSED        [ 90%]
tests/test_raw_data.py::test_cancellation_reason_only_for_churners FAILED [ 95%]
tests/test_raw_data.py::test_total_charges_match_tenure PASSED           [100%]
=========================== short test summary info ===========================
FAILED tests/test_raw_data.py::test_customer_id_unique - AssertionError: 40 r...
FAILED tests/test_raw_data.py::test_age_is_adult - AssertionError: 35 rows ha...
FAILED tests/test_raw_data.py::test_monthly_charges_positive - AssertionError...
FAILED tests/test_raw_data.py::test_total_charges_not_missing - AssertionErro...
FAILED tests/test_raw_data.py::test_category_labels[contract_type] - Assertio...
FAILED tests/test_raw_data.py::test_category_labels[payment_method] - Asserti...
FAILED tests/test_raw_data.py::test_cancellation_reason_only_for_churners - A...
======================== 7 failed, 15 passed in 0.88s =========================
```

## 2. What drives churn?

### Churn rate by contract type

| Contract | Customers | Churn rate |
|---|---|---|
| Month-to-month | 1638 | 43.9% |
| One year | 742 | 14.8% |
| Two year | 620 | 6.9% |

### My question:

| Month-to-month customers, by tenure | Customers | Churn rate |
|---|---|---|
| 0-11 months | 287 | 71.1% |
| 12-23 months | 260 | 42.3% |
| 24-47 months | 536 | 40.1% |
| 48+ months | 555 | 34.2% |

### Lazy query plan

```
SORT BY [descending: [true]] [col("churn_rate")]
  AGGREGATE[maintain_order: false]
    [len().alias("customers"), col("churn").mean().round().alias("churn_rate")] BY [col("contract_type")]
    FROM
     WITH_COLUMNS:
     [col("contract_type").str.replace(["^month-to-month$", "Month-to-month"])] 
      simple π 2/2 ["contract_type", "churn"]
        UNIQUE[maintain_order: false, keep_strategy: First] BY Some(["customer_id"])
          simple π 3/3 ["contract_type", "churn", ... 1 other column]
            Csv SCAN [data/raw/churn_raw.csv]
            PROJECT 3/15 COLUMNS
            ESTIMATED ROWS: 2482
```

What Polars optimized:

## 3. Model comparison

| Model | CV AUC (mean ± sd) | Time |
|---|---|---|
| Logistic regression | 0.832 ± 0.002 | 0.1 s |
| Gradient boosting | 0.809 ± 0.004 | 0.6 s |
| TabICL | 0.839 ± 0.006 | 85.8 s |

Which model I would deploy, and why:

## 4. App

![A prediction](screenshots/prediction.png)
![The error message for bad input](screenshots/error.png)
