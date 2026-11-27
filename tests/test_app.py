"""Tests for the form and the API. Run from the project folder:

    python -m unittest discover -s tests -v
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from flask_app import app, model  # noqa: E402

CALM = {"app_checks_per_day": 2, "portfolio_drawdown_pct": 8, "single_stock_crypto_share_pct": 10}
AVERAGE = {"app_checks_per_day": 15, "portfolio_drawdown_pct": 22, "single_stock_crypto_share_pct": 50}
STRESSED = {"app_checks_per_day": 28, "portfolio_drawdown_pct": 38, "single_stock_crypto_share_pct": 95}


class AppTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_form_page_and_post(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        res = self.client.post("/", data=STRESSED)
        self.assertIn(b"Probability of a panic sale", res.data)
        self.assertIn(b"High risk", res.data)

    def test_form_invalid_value(self):
        res = self.client.post("/", data={**CALM, "portfolio_drawdown_pct": 99})
        self.assertIn(b"must be between 5 and 40", res.data)

    def test_api_matches_model(self):
        """The API returns exactly the probability of the trained model."""
        import pandas as pd
        body = self.client.post("/api/predict", json=AVERAGE).get_json()
        expected = 1 - model.predict_proba(pd.DataFrame([AVERAGE]))[0][1]
        self.assertAlmostEqual(body["probability_panic_sale"], expected, places=4)
        self.assertAlmostEqual(body["probability_panic_sale"] + body["probability_stays_invested"], 1, places=3)

    def test_api_get_and_levels(self):
        calm = self.client.get("/api/predict", query_string=CALM).get_json()
        stressed = self.client.post("/api/predict", json=STRESSED).get_json()
        self.assertEqual(calm["risk_level"], "low")
        self.assertEqual(stressed["risk_level"], "high")
        self.assertEqual(stressed["prediction"], "panic_sale")

    def test_risk_rises_with_each_input(self):
        def panic(**change):
            return self.client.post("/api/predict", json={**AVERAGE, **change}).get_json()["probability_panic_sale"]
        base = panic()
        self.assertGreater(panic(app_checks_per_day=28), base)
        self.assertGreater(panic(portfolio_drawdown_pct=38), base)
        self.assertGreater(panic(single_stock_crypto_share_pct=95), base)

    def test_bad_inputs(self):
        self.assertEqual(self.client.post("/api/predict", json={"app_checks_per_day": 5}).status_code, 400)
        for bad in ("abc", "nan", "inf", None, "", 31):
            res = self.client.post("/api/predict", json={**CALM, "app_checks_per_day": bad})
            self.assertEqual(res.status_code, 400, msg=f"value {bad!r}")
        self.assertEqual(self.client.post("/api/predict", data="x", content_type="text/plain").status_code, 400)

    def test_cors_for_vymera_app(self):
        res = self.client.post("/api/predict", json=CALM, headers={"Origin": "https://teodemilecamps.github.io"})
        self.assertEqual(res.headers["Access-Control-Allow-Origin"], "*")
        pre = self.client.options("/api/predict", headers={"Origin": "https://x.io", "Access-Control-Request-Method": "POST"})
        self.assertEqual(pre.status_code, 204)

    def test_health(self):
        self.assertEqual(self.client.get("/api/health").get_json()["status"], "ok")


if __name__ == "__main__":
    unittest.main()
