"""Integration tests for the API endpoints."""

import pytest
from fastapi.testclient import TestClient

from src.api import app

client = TestClient(app)


class TestHealthEndpoint:
    def test_health(self):
        r = client.get("/health")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"


class TestPriceEndpoint:
    def test_price_with_ytm(self):
        r = client.post("/api/price", json={
            "face_value": 1000, "coupon_rate": 0.05,
            "settlement": "2025-01-15", "maturity": "2030-06-15",
            "frequency": 2, "day_count": "ACT/ACT", "ytm": 0.045,
        })
        assert r.status_code == 200
        data = r.json()
        assert data["dirty_price"] > 0
        assert data["clean_price"] > 0
        assert len(data["cash_flows"]) > 0

    def test_price_with_market_price(self):
        r = client.post("/api/price", json={
            "face_value": 1000, "coupon_rate": 0.05,
            "settlement": "2025-01-15", "maturity": "2030-06-15",
            "frequency": 2, "day_count": "ACT/ACT", "market_price": 1020,
        })
        assert r.status_code == 200
        data = r.json()
        assert 0 < data["ytm"] < 1

    def test_price_missing_both(self):
        r = client.post("/api/price", json={
            "face_value": 1000, "coupon_rate": 0.05,
            "settlement": "2025-01-15", "maturity": "2030-06-15",
            "frequency": 2, "day_count": "ACT/ACT",
        })
        assert r.status_code == 400

    def test_price_invalid_dates(self):
        r = client.post("/api/price", json={
            "face_value": 1000, "coupon_rate": 0.05,
            "settlement": "2030-01-15", "maturity": "2025-06-15",
            "frequency": 2, "day_count": "ACT/ACT", "ytm": 0.05,
        })
        assert r.status_code == 422


class TestElasticityEndpoint:
    def test_elasticity(self):
        r = client.post("/api/elasticity", json={
            "face_value": 1000, "coupon_rate": 0.05,
            "settlement": "2025-01-15", "maturity": "2030-06-15",
            "frequency": 2, "day_count": "ACT/ACT",
            "base_ytm": 0.05, "yield_shock_bps": 10,
        })
        assert r.status_code == 200
        data = r.json()
        assert "price_elasticity" in data
        assert len(data["price_sensitivity_curve"]) > 0


class TestScenarioEndpoint:
    def test_scenario(self):
        r = client.post("/api/scenario", json={
            "face_value": 1000, "coupon_rate": 0.05,
            "settlement": "2025-01-15", "maturity": "2030-06-15",
            "frequency": 2, "day_count": "ACT/ACT",
            "base_ytm": 0.05, "shocks_bps": [-100, 0, 100],
        })
        assert r.status_code == 200
        data = r.json()
        assert len(data["scenarios"]) == 3
        assert data["scenarios"][1]["pnl"] == 0.0
