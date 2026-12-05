# Problem 1 - High-Precision Bond Pricing Engine

Deterministic fixed-rate bond pricing in exact decimal arithmetic: day-count
conventions, business-day calendars, cash-flow schedules (incl. stubs and EOM),
price <-> yield, accrued interest, duration / convexity / DV01, zero-curve
pricing with z-spread, batch throughput, and a price-elasticity-of-demand module.

## Run (one command, < 3 minutes)

    make run
    docker build -t yubi-bond-engine . && docker run --rm yubi-bond-engine

The image build runs the full test suite (it fails if any test fails). The
container then prices the sample term sheets, audits invariants on 1,500
random out-of-sample bonds, runs the elasticity demo and benchmarks 20,000
bonds. Output is also written to `results/`.

No Docker? `pip install -r requirements.txt` then `make local` / `make test`
(Python 3.12). Interactive UI + JSON API: `make serve`, open http://localhost:8000.
The local demo writes benchmark and sample outputs to `results/`. Docker output
is written inside the container; run the local demo if you want those files on
your machine.

## Architecture / execution flow

    JSON request -> serialization (validate, Decimal/date parsing)
                 -> Bond (term sheet)  -> build_schedule (cached, backward from maturity)
                 -> _prepare (remaining cash flows, w, accrued)
                 -> price_from_yield / yield_from_clean_price (Horner PV, safeguarded Newton)
                 -> PriceResult (50-digit) -> rounded at the output boundary only

    src/bondengine/
      daycount.py   30/360 US, 30E/360, ACT/360, ACT/365F, ACT/ACT ISDA, ACT/ACT ICMA
      calendars.py  weekends + holidays; Following / Mod. Following / Preceding / Unadjusted
      bond.py       Bond model, schedule generation (stub, EOM, leap day)
      pricing.py    accrued, price<->yield, Macaulay/modified duration, convexity, DV01
      curve.py      zero-curve discounting, z-spread solver
      elasticity.py constant-elasticity demand fit, arc elasticity, optimal quote
      batch.py      order-preserving process-pool batch pricing
      invariants.py runtime invariant audit;  benchmark.py;  demo.py;  server.py (UI/API)
    tests/          86 tests: unit, edge-case, closed-form differential, invariants

## Conventions

* Yield = street yield, compounded at the coupon frequency; prices per 100 nominal.
* Dirty = sum CF_k (1+y/f)^-(w+k); clean = dirty - accrued.
* A coupon dated on the settlement day belongs to the seller (zero accrued).
* Regular coupons are rate/f; a short first stub is pro-rated by the day count.
* Internal precision 50 digits, ROUND_HALF_EVEN, no intermediate rounding.
  Outputs: prices 6 dp, yields 10 dp, risk measures 6 dp.
* Accrual uses unadjusted dates; business-day adjusted dates are used only for
  curve discounting.

## API

    POST /api/price
    {"bond": {"coupon_rate":"0.0725","frequency":2,"issue_date":"2024-03-15",
              "maturity_date":"2034-03-15","day_count":"30/360"},
     "settle":"2026-12-07", "ytm":"0.07"}        # or "clean_price":"101.39"
