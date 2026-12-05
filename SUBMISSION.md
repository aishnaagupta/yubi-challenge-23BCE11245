# Problem 1 - High-Precision Bond Pricing Engine

**Candidate Name:** Aishnaa Gupta
**Institution & Roll Identifier:** VIT Bhopal | 23BCE11245
**GitHub Repository Link:** https://github.com/aishnaagupta/yubi-challenge-23BCE11245.git
**Target Commit Hash:** https://github.com/aishnaagupta/yubi-challenge-23BCE11245

## 1. Problem Definition
Build a deterministic, high-throughput pricing engine for fixed-rate bonds that respects term-sheet conventions (day counts, frequencies, stubs, month-end and business-day rules), consumes market data (yields, prices, zero curves) and produces prices, accrued interest, risk measures and demand elasticity. Results must be exactly reproducible and invertible.

## 2. Solution Approach with Use Case
1. Trader submits a term sheet, settlement date and either a yield or a clean price (UI, JSON API or batch file).
2. Input is validated; bad rows return per-row errors and never crash a batch.
3. The engine builds the cash-flow schedule, computes accrued interest and prices; for a clean price it solves the yield.
4. The user receives clean/dirty price, accrued, yield, Macaulay/modified duration, convexity and DV01.
5. For desk analytics, the elasticity module fits demand against price and suggests a profit-maximising quote.

Trade-offs: Decimal (50 digits) over float for deterministic financial calculations and numerical consistency, at the cost of computational speed; stdlib-only runtime to keep the build reproducible; process-pool batching over threads because pricing is CPU-bound.

## 3. User Interface Design
A responsive, single-page bond pricing interface provides instrument inputs and displays valuation and interest-rate risk results. Input validation and calculation errors are
presented to the user. The interface communicates with the same JSON pricing API used by programmatic clients.

## 4. System Architecture & Technical Approach
Dirty price P = sum_k CF_k (1+y/f)^-(w+k), where w is the fraction of the current period remaining. Computing v^w once and iterating v^k gives O(n) per price with one fractional power. Risk measures come from the same pass: D_mac = sum (t_k/f) PV_k / P, D_mod = D_mac / (1+y/f), Convexity = sum t_k(t_k+1) PV_k / (f^2 (1+y/f)^2 P), DV01 = D_mod * P * 1bp.
Yield solving uses Newton with an analytic derivative inside a maintained bracket, falling back to bisection, so convergence is guaranteed because P(y) is strictly decreasing. Curve pricing discounts adjusted pay dates with continuously compounded zeros (linear in rate, flat extrapolation) and solves z-spread by bracketed bisection. Elasticity: log-log OLS for Q = A P^-e, optimal quote P* = c*e/(e-1) for e > 1, and e_P = (dlnQ/dy)/(-D_mod) ties demand sensitivity to the pricing core.

## 5. Invariants, Concurrency & Edge Conditions
Guaranteed and tested:
- Price(y) is strictly decreasing in y; convexity is positive.
- Price equals par when coupon equals yield on a coupon date (all six day counts).
- Price matches an independent closed-form annuity formula to 1e-25.
- Price -> yield -> price round-trips to 1e-20; clean + accrued = dirty.
- DV01 and convexity agree with finite differences.
- Parallel batch output equals serial output bit-for-bit; results are deterministic.
- Malformed input never raises out of a batch.

Edge cases: leap day and EOM maturities, short first stub, zero-coupon, negative yields, coupon on settlement date, settlement at or after maturity or before issue, unreachable prices, ACT/ACT year boundaries, 30/360 month-end rules, holiday-driven roll across month boundaries. 89 tests, plus a runtime audit on 1,500 random bonds with different seeds from the sample data.

## 6. Empirical Benchmarks & Performance Metrics
Environment: Python 3.12.10, Windows 11, 8 reported CPUs, 20,000 seeded synthetic bonds, 50-digit Decimal arithmetic, 4 workers.
Price from yield:
p50: 482.4 μs
p95: 1,818.1 μs
p99: 2,392.6 μs
Mean: 700.7 μs

Yield from price:
p50: 2,237.9 μs
p95: 5,006.4 μs
p99: 7,112.6 μs
Mean: 2,566.2 μs

Throughput:
Single-process: 1,047 bonds/second
Multi-process: 2,055 bonds/second
Parallel speedup: 1.96×
Parallel results matched serial results exactly.
Batch errors: 0

Invariant verification: 1,500 random out-of-sample bonds were audited with zero violations across the five tested invariants. The local automated test suite passed all 89 tests.

Execution time: The complete demonstration and benchmark finished in 54.0 seconds.

## 7. Trade-Off Analysis & Scalability Limits
Exactness costs speed: the Decimal path is the throughput bottleneck, and the yield solver dominates it (about 5x a price call). Schedule generation is cached per term sheet. At 10x scale (about 25k bonds/s/core needed) the bottlenecks are Decimal arithmetic and Python-level schedule construction. Remediation: a Rust or C++ core with fixed-point (i128) or double-double arithmetic, vectorized schedules per unique term sheet, a shared schedule cache across workers, and a sharded service behind a queue. Float results from the fast path would be verified against the Decimal engine on a sampled subset.

## 8. AI Assistance Audit Log
Tools used: ChatGPT (OpenAI) for development assistance, debugging, documentation review and implementation guidance.

Verified AI-tool issue: An AI-generated draft of the performance benchmark section contained outdated measurements from a different execution environment.

Diagnosis: The reported benchmark values were based on a Linux environment with different hardware and Python configuration. They did not represent the actual performance of the application on the target Windows environment.

Correction: Re-executed the benchmark locally using Python 3.12.10 on Windows 11 with 20,000 synthetic bonds. Replaced the outdated figures with measured results and verified the calculations through the automated test suite (89 passing tests).