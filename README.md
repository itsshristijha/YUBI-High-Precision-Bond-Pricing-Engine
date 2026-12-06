# Yubi Bond Pricing Engine

> **Problem 1 — High-Precision Bond Pricing Engine**  
> Yubi Engineering Campus Challenge

A deterministic, high-throughput bond pricing engine that handles market data, complex term-sheet conventions, day-count fractions, cash-flow schedules, and price elasticity of demand.

---

## Quick Start

### Option 1: Docker (Recommended)

```bash
docker build -t yubi-bond-engine .
docker run -p 8000:8000 yubi-bond-engine
```

Open **http://localhost:8000** for the interactive dashboard.  
API docs at **http://localhost:8000/docs**.

> Tests run automatically during Docker build. If the build succeeds, all 58 tests passed.

### Option 2: Local

```bash
pip3 install -r requirements.txt
make run
```

This runs the CLI demo on 8 sample bonds. To start the web dashboard:

```bash
make serve
```

### Run Tests

```bash
make test
```

---

## Architecture

```
yubi-challenge/
├── README.md                   # This file
├── SUBMISSION.md               # Technical engineering write-up
├── Dockerfile                  # Production container (runs tests at build)
├── requirements.txt            # Pinned dependencies
├── Makefile                    # make run | make test | make serve | make docker-run
├── sample_data/
│   └── bonds.json              # 8 evaluation bonds (all types)
├── src/
│   ├── day_count.py            # 5 ISDA day-count conventions
│   ├── cash_flow.py            # Cash-flow schedule generation
│   ├── pricing.py              # Core: price, YTM, duration, convexity, DV01
│   ├── elasticity.py           # Price elasticity & scenario analysis
│   ├── models.py               # Pydantic request/response schemas
│   ├── api.py                  # FastAPI REST service + dashboard
│   └── cli.py                  # CLI runner for sample evaluation
├── static/
│   └── index.html              # Interactive dashboard (Chart.js)
└── tests/
    ├── test_day_count.py       # 15 day-count convention tests
    ├── test_pricing.py         # 36 pricing invariant tests
    └── test_api.py             # 7 API integration tests
```

---

## API Endpoints

| Method | Path              | Description                                       |
|--------|-------------------|---------------------------------------------------|
| GET    | `/health`         | Health check                                      |
| POST   | `/api/price`      | Full pricing: clean/dirty price, YTM, duration, convexity, DV01 |
| POST   | `/api/elasticity` | Price elasticity of demand + sensitivity curve     |
| POST   | `/api/scenario`   | Multi-shock yield scenario analysis                |
| GET    | `/docs`           | Interactive API documentation (Swagger UI)         |

### Example

```bash
curl -X POST http://localhost:8000/api/price \
  -H "Content-Type: application/json" \
  -d '{
    "face_value": 1000,
    "coupon_rate": 0.05,
    "settlement": "2025-01-15",
    "maturity": "2030-06-15",
    "frequency": 2,
    "day_count": "ACT/ACT",
    "ytm": 0.045
  }'
```

---

## Features

- **5 Day-Count Conventions**: ACT/360, ACT/365, ACT/ACT (ISDA), 30/360, 30E/360
- **All Coupon Frequencies**: Annual, Semi-Annual, Quarterly, Monthly, Zero-Coupon
- **Risk Analytics**: Modified Duration, Macaulay Duration, Convexity, DV01
- **YTM Solver**: Brent's root-finding method with 1e-12 tolerance
- **Price Elasticity**: Central-difference approximation with full sensitivity curves
- **Scenario Analysis**: Multi-shock yield impact with P&L tracking
- **Interactive Dashboard**: Real-time charts, cash-flow visualization, scenario tables
- **58 Automated Tests**: Invariant verification, round-trip precision, edge cases
