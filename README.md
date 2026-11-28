# Vymera panic-risk API (Flask on PythonAnywhere)

The machine-learning model behind Vymera's **Panic risk** card. The Vymera app (front end) sends three inputs to this API and shows the probability it returns.

- Live API: https://teodemilecamps.pythonanywhere.com
- Front end that calls it: https://teodemilecamps.github.io/vymera/

## Files

| File | What it is |
|---|---|
| `fintech.py` | Builds the synthetic dataset, trains and validates the logistic regression, saves `fintech.xlsx` and `fintech.joblib` (Activity 7.1, unchanged) |
| `fintech.joblib` | Trained model: StandardScaler + LogisticRegression in one pipeline |
| `fintech.xlsx` | Synthetic dataset (2,000 rows) |
| `flask_app.py` | The whole web app in ~110 lines: loads the model, one form page, one JSON API |
| `templates/index.html` | The form page |
| `tests/test_app.py` | 8 automated tests (form, API, same probability as the model, CORS, bad inputs) |
| `requirements.txt` | Pinned versions |

## The model

| | |
|---|---|
| Inputs (this order) | `app_checks_per_day` (0–30), `portfolio_drawdown_pct` (5–40), `single_stock_crypto_share_pct` (0–100) |
| Target | `stays_invested` = 1 if the user sells less than 20% of the portfolio in the 3 trading days after the observation; 0 = panic sale |
| Output | `probability_panic_sale` = 1 − p(stays invested); `risk_level` low (< 0.30), moderate (< 0.60), high (≥ 0.60) |

## API

```
POST /api/predict
Content-Type: application/json
{"app_checks_per_day": 25, "portfolio_drawdown_pct": 21.3, "single_stock_crypto_share_pct": 26}

→ 200 {"probability_panic_sale": 0.6218, "probability_stays_invested": 0.3782,
       "prediction": "panic_sale", "risk_level": "high", "inputs": {...}}
→ 400 {"error": "invalid input", "details": {...}}  if a value is missing, not a number or out of range
```

Quick browser test: `/api/predict?app_checks_per_day=12&portfolio_drawdown_pct=20&single_stock_crypto_share_pct=40` · status: `/api/health`

The API sends CORS headers (`Access-Control-Allow-Origin: *`), so the Vymera front end on github.io is allowed to call it.

## Run locally

```bash
pip install -r requirements.txt
python flask_app.py                      # http://127.0.0.1:5000
python -m unittest discover -s tests -v  # 8 tests
```

To test the front end against the local API, open `mvp/index.html?api=http://127.0.0.1:5000`.

## Deploy / update on PythonAnywhere (about 10 minutes)

Deployed on 28 Nov 2026 at `/home/teodemilecamps/vymera-api` and tested end to end with the Vymera app.

1. **Bash console:** `git clone https://github.com/TeoDemilecamps/Fintech_Panic_Selling_Activity-7.2-.git vymera-api && cd vymera-api` (to update later: `cd ~/vymera-api && git pull`).
2. Still in the console, rebuild the model for PythonAnywhere's pre-installed packages (Flask 3.0, scikit-learn 1.6; no `pip install` needed, which also saves disk quota), then run the tests:
   `python3.13 fintech.py && python3.13 -m unittest discover -s tests -v` → all 8 tests OK. Same seed, so the same model (coefficients −0.1203, −0.0914, −0.0251).
3. **Web tab → Code section:** set **Source code** and **Working directory** to `/home/teodemilecamps/vymera-api`.
4. **WSGI configuration file:** replace its contents with:
   ```python
   import sys
   project_home = "/home/teodemilecamps/vymera-api"
   if project_home not in sys.path:
       sys.path.insert(0, project_home)
   from flask_app import app as application
   ```
5. Click **Reload**.
6. **Test the live version:**
   - https://teodemilecamps.pythonanywhere.com/api/health → `{"status": "ok", ...}`
   - https://teodemilecamps.pythonanywhere.com → the form gives a probability
   - https://teodemilecamps.github.io/vymera/ → demo panel **6 · Sell-off + panic risk (live API)**: the Panic risk card must say **"● Live prediction from teodemilecamps.pythonanywhere.com"** (62%, High).

**Keep it online:** free accounts expire after one month. Log in and click **"Run until 1 month from today"** on the Web tab (currently runs until 28 Dec 2026).
