# Experimental scope and validation protocol

## What has actually been evaluated

This repository currently evaluates a one-step predictive action gate and a finite-horizon closed-loop simulator. The plant is a synthetic double-integrator with an optional first-order actuator lag. The gate predicts one step ahead, checks position and velocity constraints, and returns ALLOW, SUBSTITUTE, or BLOCK.

The checked-in benchmark artifacts and CI workflow are the source of the reported numerical results. The benchmark is deterministic and uses fixed seeds. Re-run from a clean checkout with:

```bash
python -m unittest discover -s tests -v
python run_gate_benchmark.py
python run_episode_benchmark.py
```

## Results that may be stated

- The 10,000-case one-step synthetic benchmark recorded 3,986 raw violations, 3,836 substitutions, 150 blocks, zero post-gate violations, and zero false blocks.
- In the 30-seed × 50-episode-per-mode closed-loop benchmark, the correctly specified immediate-model gate had 0% observed failures versus 36.07% without a gate.
- In the delayed-actuator condition, the delay-aware gate reduced observed failures from 51.87% to 23.73%; failures remained.
- Under deliberate predictor mismatch (immediate predictor on delayed plant), the observed failure rate was 48.53%, and the gate did not block any steps.

These are finite-sample simulation observations, not guarantees. The zero-failure result is not a proof of safety.

## Known threats to validity

1. **Model fidelity:** the plant and actuator lag are synthetic; no physical system or independently identified plant is used.
2. **Model knowledge:** the delay-aware result assumes the gate is configured with the correct delay model. The mismatch condition shows performance can degrade substantially.
3. **State observability:** sensor noise, missing observations, state-estimation error and delayed telemetry are not modeled.
4. **Constraint coverage:** only bounded position and velocity are used. Coupled, non-convex, time-varying and resource constraints are not covered.
5. **Horizon:** the gate checks a one-step prediction. It does not establish recursive feasibility or multi-step invariance.
6. **Baselines:** current comparisons do not include a tuned control-barrier-function QP, MPC shield, or a matched optimization-based projection baseline.
7. **Statistical scope:** the finite seed set is not a broad uncertainty characterization. Report raw counts and denominators alongside rates.

## Required next experiments before stronger claims

- Freeze and publish the exact plant equations, parameter ranges, seed list, and benchmark protocol before adding new conditions.
- Sweep actuator response, time step, constraint margins, and initial-state distributions; include confidence intervals and worst-case slices.
- Inject bounded and stochastic model error, observation noise, state-estimation bias, and action delay independently and jointly.
- Compare against no shield, a correctly specified shield, a deliberately misspecified shield, and at least one optimization-based baseline under matched compute budgets.
- Test multi-step prediction and report feasibility failures separately from constraint violations.
- Add an independent implementation/reproduction of the benchmark and record environment/dependency versions.

Until those experiments are complete, describe this as a **simulation research prototype**, not a verified safe-RL controller, formal safety mechanism, or deployment-ready system.


## Analytic one-step QP baseline

The `project_action_qp` helper solves the scalar one-step projection problem for the immediate double-integrator model by intersecting the acceleration intervals implied by position, velocity and actuator bounds, then clipping the requested acceleration to the feasible interval. The `run_qp_comparison.py` runner evaluates it on the same seeded states and requested actions as the discrete-alternative gate and reports infeasibility separately from feasible projections. This is an exact solution to the stated one-step scalar problem, not a multi-step MPC shield, control-barrier certificate, recursive-feasibility result or formal safety proof.
