"""
Vymera panic-risk API (Flask, deployed on PythonAnywhere).

What it does, in three steps:
  1. Load the trained model fintech.joblib (scaler + logistic regression, built by fintech.py).
  2. Read the user's three inputs, from the HTML form or from JSON.
  3. Return the probability that the user panic sells in the next 3 trading days.

Routes:
  GET/POST /              simple HTML form (works without JavaScript)
  POST     /api/predict   JSON in, JSON out   <- the Vymera app calls this
  GET      /api/predict   same, with query parameters (quick browser test)
  GET      /api/health    status check
"""

import os

import joblib
import pandas as pd
from flask import Flask, jsonify, render_template, request

# 1. Load the model once, from the folder this file is in
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
model = joblib.load(os.path.join(BASE_DIR, "fintech.joblib"))

# Inputs in the SAME ORDER as in fintech.py, with their allowed ranges
FEATURES = {
    "app_checks_per_day": (0, 30),               # app opens per day, last 7 days
    "portfolio_drawdown_pct": (5, 40),           # % fall from the 3-month peak
    "single_stock_crypto_share_pct": (0, 100),   # % in single stocks or crypto
}

app = Flask(__name__)


@app.after_request
def allow_vymera_app(response):
    """CORS: lets the Vymera front end (another website) call this API."""
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return response


def read_inputs(data):
    """2. Check that every input is a number inside its range."""
    values, errors = {}, {}
    for name, (low, high) in FEATURES.items():
        try:
            number = float(data.get(name))
        except (TypeError, ValueError):
            errors[name] = "must be a number"
            continue
        if not low <= number <= high:  # also rejects nan
            errors[name] = f"must be between {low} and {high}"
        else:
            values[name] = number
    return values, errors


def predict(values):
    """3. Ask the model. Class 1 = stays invested, so panic = 1 - p(stays)."""
    row = pd.DataFrame([values], columns=list(FEATURES))
    p_stays = float(model.predict_proba(row)[0][1])
    p_panic = 1 - p_stays
    if p_panic < 0.30:
        level = "low"
    elif p_panic < 0.60:
        level = "moderate"
    else:
        level = "high"
    return {
        "probability_panic_sale": round(p_panic, 4),
        "probability_stays_invested": round(p_stays, 4),
        "prediction": "stays_invested" if p_stays >= 0.5 else "panic_sale",
        "risk_level": level,
        "inputs": values,
    }


@app.route("/", methods=["GET", "POST"])
def home():
    values = {"app_checks_per_day": 12, "portfolio_drawdown_pct": 20,
              "single_stock_crypto_share_pct": 40}
    result, errors = None, {}
    if request.method == "POST":
        values = request.form.to_dict()
        clean, errors = read_inputs(values)
        if not errors:
            result = predict(clean)
    return render_template("index.html", values=values, errors=errors, result=result)


@app.route("/api/predict", methods=["GET", "POST", "OPTIONS"])
def api_predict():
    if request.method == "OPTIONS":   # browser pre-flight check for CORS
        return "", 204
    data = request.get_json(silent=True) if request.method == "POST" else request.args
    if not data:
        return jsonify({"error": "send the inputs as JSON",
                        "expected": list(FEATURES)}), 400
    values, errors = read_inputs(data)
    if errors:
        return jsonify({"error": "invalid input", "details": errors}), 400
    return jsonify(predict(values))


@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "model": "logistic regression",
                    "features": list(FEATURES)})


if __name__ == "__main__":
    app.run(port=5000)
