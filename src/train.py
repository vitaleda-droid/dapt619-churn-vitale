"""Part 3: compare three models with 3-fold cross-validated AUC. Run from the repo root:  python src/train.py"""
import time

import joblib
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from tabicl import TabICLClassifier  # if tabicl won't install, see the Google Colab note in Part 3
from cleaning import clean, load_raw

SEED = 314

df = clean(load_raw())

# step 1: build the features X (a pandas DataFrame of numbers) and the target y
TEXT_COLUMNS = ["gender", "contract_type", "payment_method", "paperless_billing", "internet_service",
                "phone_service", "online_security", "tech_support"]
X = df.drop("customer_id", "churn").to_dummies(columns=TEXT_COLUMNS).to_pandas().astype(float)
y = df["churn"].to_pandas()
# the only missing values left are the ages that were 0 in the raw file: fill them with the median age
X["age"] = X["age"].fillna(X["age"].median())

# step 2: 3-fold stratified cross-validation (each fold keeps the same churn rate, ~29%)
cv = StratifiedKFold(n_splits=3, shuffle=True, random_state=SEED)

# step 3: the three models, scored with the same folds
models = {
    "Logistic regression": make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)),
    "Gradient boosting": HistGradientBoostingClassifier(random_state=SEED),
    "TabICL": TabICLClassifier(random_state=SEED),  # pretrained: fit() stores the training rows, no training happens
}
for name, model in models.items():
    start = time.perf_counter()
    auc = cross_val_score(model, X, y, cv=cv, scoring="roc_auc")
    seconds = time.perf_counter() - start
    print(f"{name:<20} AUC = {auc.mean():.3f} ± {auc.std():.3f}   ({seconds:.1f} s)")

# step 4: fit the chosen model on all of X and y, and save it with its feature columns for the app
model = models["Logistic regression"]
model.fit(X, y)
joblib.dump({"model": model, "columns": list(X.columns)}, "models/churn_model.joblib")
print("Saved models/churn_model.joblib")

# what the logistic regression learned (standardized coefficients: bigger = stronger push toward churn)
coefs = sorted(zip(X.columns, model[-1].coef_[0]), key=lambda t: abs(t[1]), reverse=True)
print("\nTop 8 coefficients")
for col, c in coefs[:8]:
    print(f"  {col:<40} {c:+.2f}")
