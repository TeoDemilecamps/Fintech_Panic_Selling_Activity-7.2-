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

1. **Files tab.** Create the folder `/home/teodemilecamps/vymera-api` and upload every file from this folder, keeping `templates/` and `tests/` as sub-folders. (Or, in a Bash console: `git clone <repo> vymera-api`.)
2. **Bash console** (once): `cd ~/vymera-api && pip install --user -r requirements.txt`, then `python -m unittest discover -s tests -v`. All 8 tests must pass. If `fintech.joblib` fails to load because of a version difference, run `python fintech.py` to rebuild it with the installed versions (same seed, same model).
3. **Web tab → Code section:**
   - **Source code:** `/home/teodemilecamps/vymera-api`  ← this was empty last time
   - **Working directory:** `/home/teodemilecamps/vymera-api`
   - **WSGI configuration file:** open it, delete everything, and paste:
     ```python
     import sys
     path = "/home/teodemilecamps/vymera-api"
     if path not in sys.path:
         sys.path.insert(0, path)
     from flask_app import app as application
     ```
4. Click **Reload**.
5. **Test the live version:**
   - https://teodemilecamps.pythonanywhere.com/api/health → `{"status": "ok", ...}`
   - https://teodemilecamps.pythonanywhere.com → the form gives a probability
   - https://teodemilecamps.github.io/vymera/ → demo panel **6 · Sell-off + panic risk (live API)**. The Panic risk card must say **"● Live prediction from teodemilecamps.pythonanywhere.com"**. If it says "offline copy", the API is not reachable: check the error log on the Web tab.

Free PythonAnywhere accounts must click **"Run until 3 months from today"** on the Web tab so the app stays online until grading is finished.
