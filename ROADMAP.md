# Roadmap

## Completed in the current prototype
- [x] ALLOW / SUBSTITUTE / BLOCK action decisions
- [x] One-step prediction with immediate and first-order delayed-actuator models
- [x] Position and velocity bounds with minimal-intervention alternatives
- [x] Fail-closed handling for predictor and constraint failures
- [x] Deterministic unit tests
- [x] 10,000-case one-step synthetic benchmark
- [x] 30-seed closed-loop benchmark across immediate, delayed and deliberately mismatched predictor modes
- [x] Published benchmark limitations and a validation protocol in [EXPERIMENTAL_SCOPE.md](docs/EXPERIMENTAL_SCOPE.md)

## Remaining research work (not yet implemented)
1. Multi-step horizon checking and explicit feasibility reporting.
2. Benchmark the new analytic one-step QP projection against the current candidate/substitution policy under matched conditions; include infeasibility and intervention-cost reporting.
3. Control-barrier-function baseline with stated assumptions.
4. Parameter and uncertainty sweeps: actuator response, plant mismatch, observation noise, delay, and constraint margins.
5. Statistical uncertainty reporting and independent reproduction.
6. Only after simulation evidence: evaluate on an independently identified plant or hardware testbed under a safety review.

A milestone becomes a research result only when its protocol is frozen, baselines are included, repeated trials are run where relevant, and limitations are documented. Finite simulation results do not establish formal safety or deployment readiness.
