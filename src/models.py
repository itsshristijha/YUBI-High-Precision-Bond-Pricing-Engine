"""Pydantic request/response models for the API."""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field

from src.cash_flow import Frequency
from src.day_count import DayCountConvention


class BondRequest(BaseModel):
    face_value: float = Field(gt=0, description="Par/face value of the bond")
    coupon_rate: float = Field(ge=0, description="Annual coupon rate as decimal (e.g. 0.05 for 5%)")
    maturity: date = Field(description="Maturity date (YYYY-MM-DD)")
    settlement: date = Field(description="Settlement date (YYYY-MM-DD)")
    frequency: Frequency = Field(default=Frequency.SEMI_ANNUAL)
    day_count: DayCountConvention = Field(default=DayCountConvention.ACT_ACT)
    market_price: float | None = Field(default=None, description="Market dirty price (provide this or ytm)")
    ytm: float | None = Field(default=None, description="Yield to maturity as decimal (provide this or market_price)")

    model_config = {"json_schema_extra": {
        "examples": [{
            "face_value": 1000,
            "coupon_rate": 0.05,
            "maturity": "2030-06-15",
            "settlement": "2025-01-15",
            "frequency": 2,
            "day_count": "ACT/ACT",
            "ytm": 0.045,
        }]
    }}


class CashFlowResponse(BaseModel):
    date: date
    coupon: float
    principal: float
    total: float
    dcf: float


class PricingResponse(BaseModel):
    dirty_price: float
    clean_price: float
    accrued_interest: float
    ytm: float
    macaulay_duration: float
    modified_duration: float
    convexity: float
    dv01: float
    cash_flows: list[CashFlowResponse]


class ElasticityRequest(BaseModel):
    face_value: float = Field(gt=0)
    coupon_rate: float = Field(ge=0)
    maturity: date
    settlement: date
    frequency: Frequency = Field(default=Frequency.SEMI_ANNUAL)
    day_count: DayCountConvention = Field(default=DayCountConvention.ACT_ACT)
    base_ytm: float = Field(description="Base yield to maturity")
    yield_shock_bps: float = Field(default=10.0, description="Shock in basis points for elasticity calc")


class ElasticityResponse(BaseModel):
    price_elasticity: float
    yield_at_base: float
    price_at_base: float
    yield_at_shocked: float
    price_at_shocked: float
    price_sensitivity_curve: list[dict]


class ScenarioRequest(BaseModel):
    face_value: float = Field(gt=0)
    coupon_rate: float = Field(ge=0)
    maturity: date
    settlement: date
    frequency: Frequency = Field(default=Frequency.SEMI_ANNUAL)
    day_count: DayCountConvention = Field(default=DayCountConvention.ACT_ACT)
    base_ytm: float
    shocks_bps: list[float] = Field(description="List of yield shocks in basis points")


class HealthResponse(BaseModel):
    status: str
    version: str
