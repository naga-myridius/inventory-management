"""
Tests for restocking API endpoints.
"""
from datetime import datetime

import pytest


class TestRestockingRecommendationsEndpoint:
    """Test suite for GET /api/restocking/recommendations."""

    def test_zero_budget_returns_no_recommendations(self, client):
        """Test that a zero budget recommends nothing."""
        response = client.get("/api/restocking/recommendations?budget=0")
        assert response.status_code == 200

        data = response.json()
        assert data["recommendations"] == []
        assert data["total_cost"] == 0
        assert data["remaining_budget"] == 0

    def test_large_budget_returns_recommendations_within_budget(self, client):
        """Test that a large budget returns non-empty recommendations without exceeding it."""
        response = client.get("/api/restocking/recommendations?budget=100000")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data["recommendations"], list)
        assert len(data["recommendations"]) > 0

        total_line_cost = sum(r["line_cost"] for r in data["recommendations"])
        assert total_line_cost <= 100000
        assert abs(data["total_cost"] - total_line_cost) < 0.01

    def test_missing_budget_returns_422(self, client):
        """Test that omitting the required budget query param returns a validation error."""
        response = client.get("/api/restocking/recommendations")
        assert response.status_code == 422

    def test_negative_budget_returns_400(self, client):
        """Test that a negative budget is rejected."""
        response = client.get("/api/restocking/recommendations?budget=-5")
        assert response.status_code == 400

        data = response.json()
        assert "detail" in data

    def test_all_recommendations_have_positive_shortfall(self, client):
        """Test that only items with a projected shortfall are recommended."""
        response = client.get("/api/restocking/recommendations?budget=100000")
        data = response.json()

        for rec in data["recommendations"]:
            assert rec["shortfall"] > 0
            assert rec["forecasted_demand"] - rec["current_demand"] == rec["shortfall"]

    def test_recommendation_structure(self, client):
        """Test that each recommendation has the expected fields and types."""
        response = client.get("/api/restocking/recommendations?budget=100000")
        data = response.json()
        assert len(data["recommendations"]) > 0

        rec = data["recommendations"][0]
        assert "sku" in rec
        assert "item_name" in rec
        assert "unit_cost" in rec
        assert "suggested_quantity" in rec
        assert "line_cost" in rec
        assert isinstance(rec["suggested_quantity"], int)
        assert isinstance(rec["unit_cost"], (int, float))
        assert abs(rec["line_cost"] - rec["suggested_quantity"] * rec["unit_cost"]) < 0.01

    def test_increasing_trend_items_ranked_first(self, client):
        """Test that items with increasing demand trend are prioritized over decreasing/stable ones."""
        response = client.get("/api/restocking/recommendations?budget=100000")
        data = response.json()
        trends = [rec["trend"] for rec in data["recommendations"]]

        trend_rank = {"increasing": 0, "stable": 1, "decreasing": 2}
        ranks = [trend_rank.get(t, 3) for t in trends]
        assert ranks == sorted(ranks)


class TestRestockingOrdersEndpoint:
    """Test suite for POST /api/restocking/orders."""

    def test_create_order_returns_201_with_submitted_status(self, client):
        """Test that a valid restocking order is created with Submitted status."""
        payload = {
            "budget": 1000,
            "items": [
                {"sku": "WDG-001", "name": "Industrial Widget Type A", "quantity": 5, "unit_price": 365.00}
            ]
        }
        response = client.post("/api/restocking/orders", json=payload)
        assert response.status_code == 201

        order = response.json()
        assert order["status"] == "Submitted"
        assert order["customer"] == "Internal Restocking"
        assert order["total_value"] == 5 * 365.00
        assert order["actual_delivery"] is None

    def test_expected_delivery_is_seven_days_after_order_date(self, client):
        """Test that the delivery lead time is a flat 7 days."""
        payload = {
            "budget": 500,
            "items": [
                {"sku": "GSK-203", "name": "High-Temperature Gasket", "quantity": 10, "unit_price": 9.75}
            ]
        }
        response = client.post("/api/restocking/orders", json=payload)
        assert response.status_code == 201

        order = response.json()
        order_date = datetime.fromisoformat(order["order_date"])
        expected_delivery = datetime.fromisoformat(order["expected_delivery"])
        assert (expected_delivery - order_date).days == 7

    def test_empty_items_returns_400(self, client):
        """Test that an order with no items is rejected."""
        response = client.post("/api/restocking/orders", json={"budget": 100, "items": []})
        assert response.status_code == 400

        data = response.json()
        assert "detail" in data

    def test_multi_warehouse_order_reports_multiple(self, client):
        """Test that an order spanning multiple warehouses sets warehouse to 'Multiple'."""
        payload = {
            "budget": 1000,
            "items": [
                {"sku": "WDG-001", "name": "Industrial Widget Type A", "quantity": 1, "unit_price": 365.00},  # San Francisco
                {"sku": "BRG-102", "name": "Steel Bearing Assembly", "quantity": 1, "unit_price": 42.50},  # London
            ]
        }
        response = client.post("/api/restocking/orders", json=payload)
        assert response.status_code == 201

        order = response.json()
        assert order["warehouse"] == "Multiple"

    def test_submitted_order_appears_in_orders_list(self, client):
        """Test that a newly created restocking order shows up via GET /api/orders."""
        payload = {
            "budget": 500,
            "items": [
                {"sku": "CTL-330", "name": "Logic Controller Board", "quantity": 20, "unit_price": 11.00}
            ]
        }
        create_response = client.post("/api/restocking/orders", json=payload)
        assert create_response.status_code == 201
        new_order_number = create_response.json()["order_number"]

        list_response = client.get("/api/orders?status=Submitted")
        assert list_response.status_code == 200
        order_numbers = [o["order_number"] for o in list_response.json()]
        assert new_order_number in order_numbers
