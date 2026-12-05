# Problem 1 – High-Precision Bond Pricing Engine

A deterministic fixed-rate bond pricing engine built using exact decimal arithmetic. It supports day-count conventions, business-day calendars, cash-flow schedules (including stubs and end-of-month rules), price-to-yield and yield-to-price conversion, accrued interest, duration, convexity, DV01, zero-curve pricing with z-spread, batch processing, and a price-elasticity-of-demand module.

## Run

### Option 1 – Docker (Recommended)

Requires Docker Desktop or Docker Engine.

```bash
docker build -t yubi-bond-engine .
docker run --rm yubi-bond-engine
```

The Docker image build runs the full automated test suite and fails if any test fails.

The container then:

- Prices the sample bond term sheets.
- Audits pricing invariants on 1,500 random out-of-sample bonds.
- Runs the price-elasticity-of-demand demonstration.
- Benchmarks batch pricing on 20,000 synthetic bonds.

The Docker demo reports its benchmark results and sample outputs inside the container. These files are not automatically copied to your local machine.

### Option 2 – Local Execution (Without Docker)

Requires Python 3.12.

Install dependencies:

```bash
pip install -r requirements.txt
```

Run the complete local demonstration:

```bash
make local
```

Run the automated test suite separately:

```bash
make test
```

**Verified test result:** 89 tests passed.

### Interactive UI and JSON API

Start the application:

```bash
make serve
```

Open the following address in your browser:

[http://localhost:8000](http://localhost:8000)

The application provides an interactive bond pricing interface and a JSON API.

The local demo writes benchmark and sample outputs to the `results/` directory.

## Architecture and Execution Flow

```text
JSON Request
    |
    v
Serialization
(validation, Decimal/date parsing)
    |
    v
Bond Term Sheet
    |
    v
build_schedule()
(cached schedule generation, backward from maturity)
    |
    v
_prepare()
(remaining cash flows, w, accrued interest)
    |
    v
Pricing Engine
(price_from_yield / yield_from_clean_price)
(Horner PV, safeguarded Newton solver)
    |
    v
PriceResult
(50-digit internal precision)
    |
    v
Output Rounding
(only at the output boundary)
```

### Project Structure

```text
src/bondengine/
    daycount.py      Day-count conventions
    calendars.py     Business-day calendars and adjustments
    bond.py          Bond model and cash-flow schedule generation
    pricing.py       Accrued interest, price/yield and risk measures
    curve.py         Zero-curve discounting and z-spread solver
    elasticity.py    Demand fitting and optimal quote calculation
    batch.py         Order-preserving process-pool batch pricing
    invariants.py    Runtime pricing invariant audits
    benchmark.py     Performance benchmarking
    demo.py          Demonstration and validation workflow
    server.py        Interactive UI and JSON API

tests/
    Unit, edge-case, closed-form differential and invariant tests

data/
    Input datasets

results/
    Benchmark and sample output files

Dockerfile
Makefile
README.md
SUBMISSION.md
requirements.txt
pyproject.toml
```

## Supported Financial Conventions

- **Yield:** Street yield, compounded at the coupon frequency.
- **Price:** Quoted per 100 units of nominal value.
- **Dirty price:** Sum of discounted future cash flows.
- **Clean price:** Dirty price minus accrued interest.

The pricing relationship is:

\[
P_{\text{dirty}} =
\sum_k CF_k(1+y/f)^{-(w+k)}
\]

where:

- \(CF_k\) is the future cash flow.
- \(y\) is the annual yield.
- \(f\) is the coupon frequency.
- \(w\) is the fractional period to the next coupon.

### Day-Count Conventions

- 30/360 US
- 30E/360
- ACT/360
- ACT/365F
- ACT/ACT ISDA
- ACT/ACT ICMA

### Business-Day Calendars

- Weekend and holiday handling.
- Following adjustment.
- Modified Following adjustment.
- Preceding adjustment.
- Unadjusted dates.

### Cash-Flow Schedule Features

- Regular coupon schedules.
- Short first stubs.
- End-of-month (EOM) handling.
- Leap-day and year-boundary handling.
- Cached schedule generation.

## Precision and Rounding

The engine uses Python's `Decimal` arithmetic with an internal precision of 50 digits.

- Rounding mode: `ROUND_HALF_EVEN`.
- No intermediate rounding during calculations.
- Prices are rounded to 6 decimal places.
- Yields are rounded to 10 decimal places.
- Risk measures are rounded to 6 decimal places.

Decimal arithmetic is used to support deterministic financial calculations and numerical consistency.

## Pricing and Risk Measures

The engine supports:

- Yield-to-price calculation.
- Price-to-yield calculation.
- Accrued interest.
- Macaulay duration.
- Modified duration.
- Convexity.
- DV01.

The yield solver uses a safeguarded Newton method to provide robust price-to-yield conversion.

## Zero-Curve Pricing

The curve module supports zero-curve discounting and z-spread calculation.

It provides a separate curve-based pricing path in addition to conventional street-yield pricing.

## Batch Pricing and Performance

The batch module supports order-preserving process-pool pricing.

The benchmark workflow evaluates 20,000 synthetic bonds and reports:

- Single-process throughput.
- Multi-process throughput.
- Parallel speedup.
- Price-to-yield and yield-to-price latency percentiles.
- Serial and parallel result parity.
- Batch errors.

Benchmark results are environment-dependent. The recorded results in `results/benchmark.json` correspond to the environment in which the local benchmark was executed.

## Runtime Invariant Audits

The engine performs runtime checks on 1,500 random out-of-sample bonds.

The audited invariants include:

| Invariant | Expected behaviour |
|---|---|
| Price-yield round trip | Recovered yield matches the original yield |
| Clean + accrued = dirty | Price components reconcile |
| Price decreases with yield | Higher yield produces lower bond price |
| Accrued interest | Non-negative accrued interest |
| Convexity | Positive convexity |

The verified demonstration reported zero violations across all five checks.

## Price Elasticity of Demand

The elasticity module supports:

- Constant-elasticity demand fitting.
- Arc elasticity calculation.
- Optimal quote calculation for a given unit cost.

The demonstration fits a demand relationship and calculates the profit-maximising quote.

## JSON API

### Endpoint

`POST /api/price`

### Example Request

```json
{
  "bond": {
    "coupon_rate": "0.0725",
    "frequency": 2,
    "issue_date": "2024-03-15",
    "maturity_date": "2034-03-15",
    "day_count": "30/360"
  },
  "settle": "2026-12-07",
  "ytm": "0.07"
}
```

Alternatively, provide `clean_price` instead of `ytm` to calculate the corresponding yield.

## Design Decisions and Trade-offs

- **Decimal over float:** Uses 50-digit internal precision for deterministic financial calculations.
- **Output-boundary rounding:** Avoids intermediate rounding and preserves calculation precision.
- **Safeguarded Newton solver:** Combines efficient convergence with numerical safeguards.
- **Process-pool batch execution:** Uses multiple processes for CPU-bound pricing workloads.
- **Standard-library-oriented runtime:** Keeps the core pricing engine lightweight and reproducible.
- **Automated validation:** Uses unit tests, edge-case tests, differential checks and runtime invariants.

## Validation Summary

The project was verified through:

- 89 automated tests passing.
- Sample bond pricing demonstrations.
- Runtime invariant audits on 1,500 random out-of-sample bonds.
- Price-yield conversion checks.
- Batch pricing and serial-parallel parity checks.
- Docker image build and container execution.
- Performance benchmarking on 20,000 synthetic bonds.
