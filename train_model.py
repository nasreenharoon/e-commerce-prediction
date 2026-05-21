"""
============================================================
 Indian E-Commerce — Purchase Prediction Model Training
 Follows the Elite ML Pipeline pattern:
   Data Cleaning → Feature Engineering → SMOTE → GridSearchCV
 Reference : Customer Churn project (train_elite_model.py)
============================================================
"""

import pandas as pd
import numpy as np
import pickle
import warnings
from pathlib import Path

from sklearn.model_selection import train_test_split, GridSearchCV
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.metrics import classification_report, accuracy_score, roc_auc_score, confusion_matrix

try:
    from imblearn.over_sampling import SMOTE
except ImportError:
    import subprocess, sys
    subprocess.check_call([sys.executable, "-m", "pip", "install", "imbalanced-learn"])
    from imblearn.over_sampling import SMOTE

warnings.filterwarnings("ignore")

print("=" * 60)
print("  INDIAN E-COMMERCE — ELITE ML PIPELINE (Purchase Predict)")
print("=" * 60)

# ─────────────────────────────────────────────
#  1. Load Dataset
# ─────────────────────────────────────────────
BASE_DIR = Path(__file__).parent
DATA_PATH = BASE_DIR / "indian_ecommerce_dataset.csv"

print(f"\n[1] Loading dataset from: {DATA_PATH}")
df = pd.read_csv(DATA_PATH)
print(f"    Shape: {df.shape}")
print(f"    Columns: {list(df.columns)}")

# ─────────────────────────────────────────────
#  2. Data Cleaning
# ─────────────────────────────────────────────
print("\n[2] Cleaning data...")

# Drop ID / name columns + leaky post-purchase columns
DROP_COLS = ["order_id", "customer_id", "customer_name", "product_id",
             "product_name", "brand", "purchase_date",
             "revenue", "discount_price", "order_status"]  # remove leaky cols
df.drop(columns=[c for c in DROP_COLS if c in df.columns], inplace=True)

# Convert numeric columns
numeric_cols = ["price", "discount_price", "discount_percentage", "rating",
                "quantity", "revenue", "session_duration_mins",
                "pages_viewed", "age"]
for col in numeric_cols:
    if col in df.columns:
        df[col] = pd.to_numeric(df[col], errors="coerce")

# Fill nulls
df["rating"].fillna(df["rating"].median(), inplace=True)
df["session_duration_mins"].fillna(df["session_duration_mins"].median(), inplace=True)
df.fillna(0, inplace=True)

print(f"    Shape after cleaning: {df.shape}")
print(f"    Target distribution:\n{df['purchased'].value_counts()}")

# ─────────────────────────────────────────────
#  3. Feature Engineering
# ─────────────────────────────────────────────
print("\n[3] Engineering features...")

# Derived features (only from non-leaky columns)
df["discount_ratio"]     = df["discount_percentage"] / 100
df["engagement_score"]   = df["session_duration_mins"] * df["pages_viewed"]
df["cart_to_purchase"]   = df["added_to_cart"] * (1 - df["cart_abandonment"])
df["high_discount"]      = (df["discount_percentage"] > 30).astype(int)
df["high_rated"]         = (df["rating"] >= 4.0).astype(int)
df["is_young"]           = (df["age"] < 30).astype(int)

# Encode all categorical columns
categorical_cols = df.select_dtypes(include="object").columns.tolist()
print(f"    Encoding categoricals: {categorical_cols}")

encoders = {}
for col in categorical_cols:
    le = LabelEncoder()
    df[col] = le.fit_transform(df[col].astype(str))
    encoders[col] = le

# ─────────────────────────────────────────────
#  4. Train / Test Split
# ─────────────────────────────────────────────
X = df.drop("purchased", axis=1)
y = df["purchased"]

print(f"\n[4] Feature matrix shape: {X.shape}")
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

# ─────────────────────────────────────────────
#  5. SMOTE — Handle Class Imbalance
# ─────────────────────────────────────────────
print("\n[5] Applying SMOTE for class balancing...")
smote = SMOTE(random_state=42)
X_train_sm, y_train_sm = smote.fit_resample(X_train, y_train)
print(f"    Before SMOTE: {dict(y_train.value_counts())}")
print(f"    After  SMOTE: {dict(pd.Series(y_train_sm).value_counts())}")

# ─────────────────────────────────────────────
#  6. Model Training + GridSearchCV
# ─────────────────────────────────────────────
print("\n[6] Training Random Forest with GridSearchCV (Elite Pipeline)...")

rf = RandomForestClassifier(random_state=42, n_jobs=-1)

param_grid = {
    "n_estimators": [100, 200],
    "max_depth":    [8, 15, None],
    "min_samples_split": [2, 5],
    "min_samples_leaf":  [1, 2]
}

grid = GridSearchCV(
    estimator=rf,
    param_grid=param_grid,
    cv=5,
    scoring="roc_auc",
    n_jobs=-1,
    verbose=1
)
grid.fit(X_train_sm, y_train_sm)

best_model = grid.best_estimator_
print(f"\n    Best Parameters : {grid.best_params_}")
print(f"    Best CV AUC     : {grid.best_score_:.4f}")

# ─────────────────────────────────────────────
#  7. Evaluation
# ─────────────────────────────────────────────
print("\n[7] Evaluating on Test Set...")
y_pred  = best_model.predict(X_test)
y_proba = best_model.predict_proba(X_test)[:, 1]

accuracy = accuracy_score(y_test, y_pred)
auc      = roc_auc_score(y_test, y_proba)

print(f"\n    Accuracy : {accuracy:.4f}")
print(f"    AUC-ROC  : {auc:.4f}")
print("\n    Classification Report:")
print(classification_report(y_test, y_pred, target_names=["Not Purchased", "Purchased"]))

# Feature Importances
importances = sorted(zip(X.columns, best_model.feature_importances_),
                     key=lambda x: -x[1])
print("\n    Top 10 Feature Importances:")
for feat, imp in importances[:10]:
    bar = "#" * int(imp * 100)
    print(f"    {feat:<35} {bar} {imp:.4f}")

# Save feature names for inference
encoders["_feature_names_"] = list(X.columns)
encoders["_n_features_"]    = len(X.columns)

# ─────────────────────────────────────────────
#  8. Save Model & Encoders
# ─────────────────────────────────────────────
print("\n[8] Saving model artifacts...")
model_path   = BASE_DIR / "purchase_prediction_model.pkl"
encoder_path = BASE_DIR / "encoders.pkl"

with open(model_path,   "wb") as f: pickle.dump(best_model, f)
with open(encoder_path, "wb") as f: pickle.dump(encoders, f)

print(f"    [OK] Model   saved -> {model_path}")
print(f"    [OK] Encoders saved -> {encoder_path}")
print("\n" + "=" * 60)
print("  ELITE ML PIPELINE COMPLETE!")
print(f"  AUC-ROC: {auc:.4f}  |  Accuracy: {accuracy:.4f}")
print("=" * 60)
