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


## Executed 10,000-case result

CI run `51773464577` completed 10,000 seeded one-step state-action cases. The raw requested-action violation rate was 39.86% (3,986/10,000). The gate intervened on 3,986 cases: 3,836 substitutions and 150 blocks. No selected action violated the declared next-state constraints in this test set (0/9,850 selected actions). The result is conditional on exact state and dynamics knowledge in this synthetic one-step simulator; it is not a formal safety proof or a closed-loop robustness result.
