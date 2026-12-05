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
| 1 | Exact duplicate rows | 40 (20 customers twice) | `test_customer_id_unique` | Removed the second copy of each of the 20 customers who appeared twice (20 rows removed). |
| 2 | Age is 0 | 35 | `test_age_is_adult` | Replaced the invalid ages (0) with the median age. |
| 3 | Lowercase `month-to-month` | 40 | `test_category_labels[contract_type]` | Changed to "Month-to-month" to match the other rows. |
| 4 | `"Electronic check "` has a trailing space | 31 | `test_category_labels[payment_method]` | Removed the trailing space. |
| 5 | Negative monthly charges | 4 | `test_monthly_charges_positive` | Their total charges closely matched (within about 5%) tenure × the positive monthly charge. This showed that the charge amounts were correct and the negative signs were most likely data-entry errors. Because the underlying values were valid, I converted them to positive charges rather than removing the records and losing useful customer information. |
| 6 | Missing total charges | 42 | `test_total_charges_not_missing` | Filled with 0, because all of these customers had 0 months of tenure and hadn't been billed yet. |
| 7 | `cancellation_reason` is only filled in for churners | 877 | `test_cancellation_reason_only_for_churners` | Dropped, because it's only filled in after a customer leaves, so it would leak the answer. |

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

### My question: How does churn change with tenure for month-to-month customers?

| Month-to-month customers, by tenure | Customers | Churn rate |
|---|---|---|
| 0-11 months | 287 | 71.1% |
| 12-23 months | 260 | 42.3% |
| 24-47 months | 536 | 40.1% |
| 48+ months | 555 | 34.2% |

Churn was highest in the first year, at about 71%, and fell steadily to about 34% after four years. Retention efforts should focus on newer customers.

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

What Polars optimized: The plan showed "PROJECT 3/15 COLUMNS", so Polars read only the 3 columns the query needed out of 15. That saves memory and time.

## 3. Model comparison

| Model | CV AUC (mean ± sd) | Time |
|---|---|---|
| Logistic regression | 0.832 ± 0.002 | 0.1 s |
| Gradient boosting | 0.809 ± 0.004 | 0.6 s |
| TabICL | 0.839 ± 0.006 | 85.8 s |

Which model I would deploy, and why: I would deploy logistic regression. TabICL scored slightly higher (0.839 vs 0.832 AUC), but it took 86 seconds instead of 0.1 and needs a 110 MB model download. Logistic regression also shows why a customer is flagged: longer tenure lowers churn risk, while month-to-month contracts and fiber internet raise it. The retention team can act on that.

Another reason I would choose logistic regression is that it is much easier and cheaper to retrain. The model trains in about 0.1 seconds on a standard laptop, so it can be updated whenever new customer data becomes available with essentially no additional cost or infrastructure requirements. In contrast, TabICL took roughly 86 seconds to run, requires downloading a pretrained model of about 110 MB, and depends on external access to Hugging Face. Since customer behavior and churn patterns can change over time, being able to retrain a model quickly and frequently is often more valuable than gaining only 0.007 AUC in predictive performance. Gradient boosting scored lowest (0.809), so it wasn't worth its extra complexity.

## 4. App

![A prediction](screenshots/prediction.png)
![The error message for bad input](screenshots/error.png)
