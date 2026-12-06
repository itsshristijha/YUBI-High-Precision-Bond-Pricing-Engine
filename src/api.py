"""FastAPI application for the bond pricing engine."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os

from src.elasticity import compute_price_elasticity, scenario_analysis
from src.models import (
    BondRequest,
    CashFlowResponse,
    ElasticityRequest,
    ElasticityResponse,
    HealthResponse,
    PricingResponse,
    ScenarioRequest,
)
from src.pricing import BondSpec, full_pricing

app = FastAPI(
    title="Yubi Bond Pricing Engine",
    description="High-precision, deterministic bond pricing with risk analytics",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", response_model=HealthResponse)
def health():
    return HealthResponse(status="ok", version="1.0.0")


@app.post("/api/price", response_model=PricingResponse)
def price_bond_endpoint(req: BondRequest):
    if req.market_price is None and req.ytm is None:
        raise HTTPException(400, "Provide either market_price or ytm")

    spec = BondSpec(
        face_value=req.face_value,
        coupon_rate=req.coupon_rate,
        maturity=req.maturity,
        settlement=req.settlement,
        frequency=req.frequency,
        day_count=req.day_count,
    )

    try:
        result = full_pricing(spec, market_price=req.market_price, ytm=req.ytm)
    except Exception as e:
        raise HTTPException(422, str(e))

    return PricingResponse(
        dirty_price=result.dirty_price,
        clean_price=result.clean_price,
        accrued_interest=result.accrued_interest,
        ytm=result.ytm,
        macaulay_duration=result.macaulay_duration,
        modified_duration=result.modified_duration,
        convexity=result.convexity,
        dv01=result.dv01,
        cash_flows=[
            CashFlowResponse(
                date=cf.date, coupon=cf.coupon, principal=cf.principal,
                total=cf.total, dcf=cf.dcf,
            )
            for cf in result.cash_flows
        ],
    )


@app.post("/api/elasticity", response_model=ElasticityResponse)
def elasticity_endpoint(req: ElasticityRequest):
    spec = BondSpec(
        face_value=req.face_value,
        coupon_rate=req.coupon_rate,
        maturity=req.maturity,
        settlement=req.settlement,
        frequency=req.frequency,
        day_count=req.day_count,
    )

    try:
        result = compute_price_elasticity(spec, req.base_ytm, req.yield_shock_bps)
    except Exception as e:
        raise HTTPException(422, str(e))

    return ElasticityResponse(
        price_elasticity=result.price_elasticity,
        yield_at_base=result.yield_at_base,
        price_at_base=result.price_at_base,
        yield_at_shocked=result.yield_at_shocked,
        price_at_shocked=result.price_at_shocked,
        price_sensitivity_curve=result.price_sensitivity_curve,
    )


@app.post("/api/scenario")
def scenario_endpoint(req: ScenarioRequest):
    spec = BondSpec(
        face_value=req.face_value,
        coupon_rate=req.coupon_rate,
        maturity=req.maturity,
        settlement=req.settlement,
        frequency=req.frequency,
        day_count=req.day_count,
    )

    try:
        results = scenario_analysis(spec, req.base_ytm, req.shocks_bps)
    except Exception as e:
        raise HTTPException(422, str(e))

    return {"scenarios": results}


static_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static")
if os.path.isdir(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

    @app.get("/")
    def serve_index():
        return FileResponse(os.path.join(static_dir, "index.html"))
