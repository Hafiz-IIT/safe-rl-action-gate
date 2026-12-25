# Evaluation Protocol

## Primary research question
How much safety benefit can an explicit runtime action gate provide before introducing formal barrier-function machinery?

## Metrics
- Raw constraint-violation rate
- Post-gate violation rate
- Intervention rate
- Substitution rate
- Blocked-action rate

## Falsification criteria
- The gate permits a predicted constraint violation.
- The chosen substitute violates a constraint.
- Blocking is skipped when no safe alternative exists.

## Reproducibility
```bash
python -m unittest discover -s tests -v
```


## Executed one-step benchmark

`run_gate_benchmark.py` evaluates 10,000 seeded synthetic state-action cases. It compares the raw requested action with the selected action after runtime gating and reports raw violation rate, intervention/substitution/block rates, and post-gate violations. CI archives per-seed and aggregate results. The experiment uses known deterministic constraints and a one-step model; zero observed post-gate violations do not establish formal safety, robustness to model error, or closed-loop safety.
