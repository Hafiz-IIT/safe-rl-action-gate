# Safe RL Action Gate

A small predictive runtime gate that checks candidate actions against state constraints and either allows the action, substitutes a minimally different safe alternative, or blocks it.

## Implemented
- ALLOW / SUBSTITUTE / BLOCK decisions
- position and velocity constraints
- minimal-intervention action substitution
- exact one-step scalar QP projection helper for the immediate double-integrator model
- paired one-step comparison runner against the discrete-alternative gate, with infeasibility and intervention metrics
- fail-closed simulation and constraint error handling
- pluggable one-step predictor, including first-order delayed actuator dynamics
- one-step 10,000-case benchmark
- 30-seed closed-loop episode benchmark with immediate and delayed actuator models
- episode failure, task return, blocked duration and intervention metrics

## Executed results

The 10,000-case one-step benchmark recorded 3,986 raw violations; the gate substituted 3,836 actions and blocked 150, with zero post-gate violations and zero false blocks.

The episode benchmark used 30 seeds × 50 episodes per mode:
- Immediate plant: failure rate 36.07% without a gate versus 0% with the correctly specified gate; success 63.93% versus 100%.
- Delayed plant: failure rate 51.87% without a gate versus 23.73% with the delay-aware gate; task success 29.93% versus 52.20%.
- Delayed plant with the intentionally misspecified immediate predictor: failure rate 48.53%, with no blocked steps.

[Archived benchmark artifact](https://github.com/Hafiz-IIT/safe-rl-action-gate/actions/runs/52157291399).

## Limitations

The delayed actuator is a synthetic first-order lag model. Even the delay-aware gate retained a 23.73% episode failure rate in this finite benchmark. A finite benchmark with zero observed violations is not a formal safety proof. No sensor noise, state-estimation uncertainty, adversarial model error, physical system or robotics deployment is included.


## Reproduce the one-step QP comparison

```bash
python run_qp_comparison.py
python -m unittest discover -s tests -v
```

The runner evaluates the exact scalar one-step QP projection and the discrete-alternative gate on paired seeded states and requested actions. It reports QP infeasibility separately from feasible projections, along with post-projection constraint violations and intervention magnitude. The CI run [52601130936](https://github.com/Hafiz-IIT/safe-rl-action-gate/actions/runs/52601130936) executes the comparison and archives the result with the other benchmark outputs. This remains a one-step synthetic comparison, not a closed-loop QP-versus-gate study.
