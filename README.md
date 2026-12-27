# Safe RL Action Gate

A small predictive runtime gate that checks candidate actions against state constraints and either allows the action, substitutes a minimally different safe alternative, or blocks it.

## Implemented
- ALLOW / SUBSTITUTE / BLOCK decisions
- position and velocity constraints
- minimal-intervention action substitution
- fail-closed simulation and constraint error handling
- pluggable one-step predictor, including first-order delayed actuator dynamics
- one-step 10,000-case benchmark
- closed-loop episode benchmark with immediate and delayed actuator models
- episode failure, task return, blocked duration and intervention metrics

## Benchmarks

The one-step benchmark evaluates independent synthetic state-action cases. The episode benchmark compares:
- immediate actuator without a gate and with a correctly specified gate
- delayed actuator without a gate
- delayed actuator with a delay-aware gate
- delayed actuator with an intentionally misspecified immediate-model gate

Initial states are paired across modes. The delayed model uses first-order actuator lag; this is a synthetic model, not an identified physical actuator.

## Limitations

A finite benchmark with zero observed violations is not a formal safety proof. No sensor noise, state-estimation uncertainty, adversarial model error, physical system or robotics deployment is included.
