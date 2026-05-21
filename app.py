"""
====================================================
 Flask Backend — Indian E-Commerce Analytics Dashboard
====================================================
"""

from flask import Flask, render_template, jsonify, request
import csv, os, pickle, json
import numpy as np

app = Flask(__name__)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ── CSV Helper ─────────────────────────────────────
def read_csv(filename):
    path = os.path.join(BASE_DIR, filename)
    if not os.path.exists(path):
        return []
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))

# ── Load Model & Encoders at startup ──────────────
model, encoders = None, {}
try:
    with open(os.path.join(BASE_DIR, "purchase_prediction_model.pkl"), "rb") as f:
        model = pickle.load(f)
    with open(os.path.join(BASE_DIR, "encoders.pkl"), "rb") as f:
        encoders = pickle.load(f)
    print(f"[OK] Model loaded  | Features: {encoders.get('_n_features_', 'N/A')}")
except Exception as e:
    print(f"[WARN] Model not loaded: {e}")

# ── Cache customer profiles from dataset ──────────
customers_cache = {}
try:
    dataset_path = os.path.join(BASE_DIR, "indian_ecommerce_dataset.csv")
    if os.path.exists(dataset_path):
        with open(dataset_path, newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                cust_id = row.get("customer_id")
                if cust_id:
                    customers_cache[cust_id.strip().upper()] = {
                        "gender": row.get("gender"),
                        "age": int(row.get("age")) if row.get("age") else 28,
                        "city": row.get("city"),
                        "state": row.get("state"),
                        "category": row.get("category"),
                        "price": float(row.get("price")) if row.get("price") else 1499.0,
                        "discount_percentage": int(float(row.get("discount_percentage"))) if row.get("discount_percentage") else 25,
                        "rating": float(row.get("rating")) if row.get("rating") else 4.2,
                        "quantity": int(row.get("quantity")) if row.get("quantity") else 2,
                        "payment_method": row.get("payment_method"),
                        "session_duration_mins": float(row.get("session_duration_mins")) if row.get("session_duration_mins") else 18.5,
                        "pages_viewed": int(row.get("pages_viewed")) if row.get("pages_viewed") else 12,
                        "added_to_cart": int(row.get("added_to_cart")) if row.get("added_to_cart") else 1,
                        "cart_abandonment": int(row.get("cart_abandonment")) if row.get("cart_abandonment") else 0,
                        "device_type": row.get("device_type")
                    }
        print(f"[OK] Cached {len(customers_cache)} unique customers from dataset.")
except Exception as e:
    print(f"[WARN] Customer cache failed: {e}")

# ── Routes ─────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")

# ── Customer ID Lookup ─────────────────────────────
@app.route("/api/customer/<customer_id>")
def api_customer(customer_id):
    customer = customers_cache.get(customer_id.strip().upper())
    if not customer:
        return jsonify({"error": f"Customer ID '{customer_id}' not found"}), 404
    return jsonify(customer)

# ── KPIs ──────────────────────────────────────────
@app.route("/api/kpis")
def api_kpis():
    MONTHS = {"1":"Jan","2":"Feb","3":"Mar","4":"Apr","5":"May","6":"Jun",
               "7":"Jul","8":"Aug","9":"Sep","10":"Oct","11":"Nov","12":"Dec"}
    cities   = read_csv("city_sales.csv")
    payments = read_csv("payment_usage.csv")
    monthly  = read_csv("monthly_sales.csv")
    cats     = read_csv("top_products.csv")

    total_revenue = sum(float(r.get("city_revenue", 0)) for r in cities)
    total_txns    = sum(int(r.get("count", 0))          for r in payments)
    top_city      = max(cities,   key=lambda r: float(r.get("city_revenue", 0)), default={})
    top_payment   = max(payments, key=lambda r: int(r.get("count", 0)),          default={})
    peak          = max(monthly,  key=lambda r: float(r.get("total_sales", 0)),  default={})
    top_cat       = cats[0] if cats else {}

    return jsonify({
        "total_revenue":   round(total_revenue, 2),
        "total_txns":      total_txns,
        "avg_order_value": round(total_revenue / total_txns, 2) if total_txns else 0,
        "top_city":        top_city.get("city", "—"),
        "top_payment":     top_payment.get("payment_method", "—"),
        "peak_month":      MONTHS.get(str(peak.get("month","")).strip(), "—"),
        "peak_sales":      round(float(peak.get("total_sales", 0)), 2),
        "top_category":    top_cat.get("category", "—"),
        "city_count":      len(cities),
    })

# ── Monthly Sales ──────────────────────────────────
@app.route("/api/monthly_sales")
def api_monthly_sales():
    MONTHS = {"1":"Jan","2":"Feb","3":"Mar","4":"Apr","5":"May","6":"Jun",
               "7":"Jul","8":"Aug","9":"Sep","10":"Oct","11":"Nov","12":"Dec"}
    data = read_csv("monthly_sales.csv")
    data.sort(key=lambda r: int(r.get("month", 0)))
    return jsonify([{
        "month":  MONTHS.get(str(r["month"]).strip(), f"M{r['month']}"),
        "sales":  round(float(r.get("total_sales", 0)), 2),
        "orders": int(r.get("total_orders", 0))
    } for r in data])

# ── City Sales ─────────────────────────────────────
@app.route("/api/city_sales")
def api_city_sales():
    data = read_csv("city_sales.csv")
    return jsonify([{
        "city":        r["city"].title(),
        "revenue":     round(float(r.get("city_revenue", 0)), 2),
        "order_count": int(r.get("order_count", 0))
    } for r in data])

# ── State Sales ────────────────────────────────────
@app.route("/api/state_sales")
def api_state_sales():
    data = read_csv("state_sales.csv")
    return jsonify([{
        "state":       r["state"].title(),
        "revenue":     round(float(r.get("state_revenue", 0)), 2),
        "order_count": int(r.get("order_count", 0))
    } for r in data])

# ── Payment Usage ──────────────────────────────────
@app.route("/api/payment_usage")
def api_payment_usage():
    data = read_csv("payment_usage.csv")
    return jsonify([{
        "type":    r["payment_method"],
        "count":   int(r.get("count", 0)),
        "revenue": round(float(r.get("payment_revenue", 0)), 2)
    } for r in data])

# ── Top Categories ─────────────────────────────────
@app.route("/api/top_products")
def api_top_products():
    data = read_csv("top_products.csv")
    return jsonify([{
        "product_id": r.get("category", "Unknown"),   # now shows category name
        "revenue":    round(float(r.get("revenue", 0)), 2),
        "orders":     int(r.get("orders", 0)),
        "avg_rating": float(r.get("avg_rating", 0))
    } for r in data])

# ── Device Usage ───────────────────────────────────
@app.route("/api/device_usage")
def api_device_usage():
    data = read_csv("device_usage.csv")
    return jsonify([{
        "device": r["device_type"],
        "count":  int(r.get("count", 0))
    } for r in data])

# ── Age Analysis ───────────────────────────────────
@app.route("/api/age_analysis")
def api_age_analysis():
    data = read_csv("age_analysis.csv")
    return jsonify([{
        "age_group":    r["age_group"],
        "orders":       int(r.get("orders", 0)),
        "revenue":      round(float(r.get("revenue", 0)), 2),
        "purchase_rate": round(float(r.get("purchase_rate", 0)) * 100, 1)
    } for r in data])

# ── Gender Analysis ────────────────────────────────
@app.route("/api/gender_analysis")
def api_gender_analysis():
    data = read_csv("gender_analysis.csv")
    return jsonify([{
        "gender":  r["gender"],
        "count":   int(r.get("count", 0)),
        "revenue": round(float(r.get("revenue", 0)), 2)
    } for r in data])

# ── Prediction ─────────────────────────────────────
@app.route("/api/predict", methods=["POST"])
def api_predict():
    if model is None:
        return jsonify({"error": "Model not loaded yet. Please run train_model.py first."}), 503
    try:
        payload = request.get_json() or {}
        n = encoders.get("_n_features_", model.n_features_in_)
        sample = np.zeros((1, n))
        col_map = {name: i for i, name in enumerate(encoders.get("_feature_names_", []))}
        defaults = {
            "age": 28, "price": 1499, "discount_percentage": 25,
            "rating": 4.2, "quantity": 2,
            "session_duration_mins": 18.5, "pages_viewed": 12,
            "added_to_cart": 1, "cart_abandonment": 0,
            "month": 11, "dow": 6,
            "discount_ratio": 0.25, "engagement_score": 222,
            "cart_to_purchase": 1, "high_discount": 0,
            "high_rated": 1, "is_young": 1,
        }
        merged = {**defaults, **payload}
        
        # Calculate derived features from the user inputs
        try:
            merged["discount_ratio"] = float(merged.get("discount_percentage", 0)) / 100
        except Exception:
            merged["discount_ratio"] = 0.0
            
        try:
            merged["engagement_score"] = float(merged.get("session_duration_mins", 0)) * float(merged.get("pages_viewed", 0))
        except Exception:
            merged["engagement_score"] = 0.0
            
        try:
            merged["cart_to_purchase"] = float(merged.get("added_to_cart", 0)) * (1.0 - float(merged.get("cart_abandonment", 0)))
        except Exception:
            merged["cart_to_purchase"] = 0.0
            
        try:
            merged["high_discount"] = 1 if float(merged.get("discount_percentage", 0)) > 30 else 0
        except Exception:
            merged["high_discount"] = 0
            
        try:
            merged["high_rated"] = 1 if float(merged.get("rating", 0)) >= 4.0 else 0
        except Exception:
            merged["high_rated"] = 0
            
        try:
            merged["is_young"] = 1 if float(merged.get("age", 0)) < 30 else 0
        except Exception:
            merged["is_young"] = 0

        # Map merged inputs to features vector
        for feat, val in merged.items():
            if feat in col_map:
                # If there's an encoder for this column, transform the categorical string to label
                if feat in encoders and hasattr(encoders[feat], "transform"):
                    try:
                        val_str = str(val).strip()
                        encoded_val = encoders[feat].transform([val_str])[0]
                        sample[0, col_map[feat]] = encoded_val
                    except Exception:
                        try:
                            sample[0, col_map[feat]] = float(val)
                        except ValueError:
                            sample[0, col_map[feat]] = 0
                else:
                    try:
                        sample[0, col_map[feat]] = float(val)
                    except (ValueError, TypeError):
                        sample[0, col_map[feat]] = 0

        result = model.predict(sample)
        proba = model.predict_proba(sample)[0].tolist() if hasattr(model, "predict_proba") else None
        return jsonify({
            "prediction": int(result[0]),
            "label": "Will Purchase" if int(result[0]) == 1 else "Will Not Purchase",
            "probability": proba,
            "confidence": round(max(proba) * 100, 1) if proba else None,
            "profile_used": merged
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(debug=True, port=5050)
