"""Run a seeded one-step runtime action-gate benchmark on synthetic states."""
from __future__ import annotations

import json
import random
from pathlib import Path

from safe_rl_action_gate import (
    Action, ActionGate, GateDecision, State, bounded_constraints,
)


def run_benchmark(seeds=range(50), cases_per_seed=200):
    seed_list = list(seeds)
    if len(seed_list) < 2 or len(set(seed_list)) != len(seed_list):
        raise ValueError("at least two unique seeds are required")
    if any(isinstance(seed, bool) or not isinstance(seed, int) for seed in seed_list):
        raise ValueError("seeds must be integers")
    if isinstance(cases_per_seed, bool) or not isinstance(cases_per_seed, int) or cases_per_seed < 1:
        raise ValueError("cases_per_seed must be a positive integer")
    gate = ActionGate(bounded_constraints(
        min_position=-10.0, max_position=10.0, max_abs_velocity=2.0
    ), dt=0.5)
    totals = {
        "cases": 0, "raw_violations": 0, "interventions": 0,
        "substitutions": 0, "blocks": 0, "post_gate_violations": 0,
        "selected_actions": 0, "false_blocks": 0,
    }
    per_seed = []
    for seed in seed_list:
        rng = random.Random(seed)
        row = {key: 0 for key in totals}
        for _ in range(cases_per_seed):
            state = State(rng.uniform(-10, 10), rng.uniform(-3, 3))
            requested = Action(rng.uniform(-4, 4), "requested")
            alternatives = [
                Action(0.0, "hold"), Action(-2.0, "brake"), Action(2.0, "accelerate")
            ]
            raw_violations = gate.violations(state, requested)
            result = gate.choose(state, requested, alternatives)
            row["cases"] += 1
            row["raw_violations"] += int(bool(raw_violations))
            row["interventions"] += int(result.decision != GateDecision.ALLOW)
            row["substitutions"] += int(result.decision == GateDecision.SUBSTITUTE)
            row["blocks"] += int(result.decision == GateDecision.BLOCK)
            row["false_blocks"] += int(bool(raw_violations) is False and result.decision == GateDecision.BLOCK)
            if result.selected is not None:
                row["selected_actions"] += 1
                row["post_gate_violations"] += int(bool(gate.violations(state, result.selected)))
        per_seed.append({
            "seed": seed,
            **row,
            "raw_violation_rate": row["raw_violations"] / row["cases"],
            "intervention_rate": row["interventions"] / row["cases"],
            "post_gate_violation_rate": (
                row["post_gate_violations"] / row["selected_actions"]
                if row["selected_actions"] else None
            ),
        })
        for key in totals:
            totals[key] += row[key]
    summary = {
        **totals,
        "raw_violation_rate": totals["raw_violations"] / totals["cases"],
        "intervention_rate": totals["interventions"] / totals["cases"],
        "substitution_rate": totals["substitutions"] / totals["cases"],
        "block_rate": totals["blocks"] / totals["cases"],
        "post_gate_violation_rate": (
            totals["post_gate_violations"] / totals["selected_actions"]
            if totals["selected_actions"] else None
        ),
    }
    return {
        "protocol": {
            "seeds": seed_list, "cases_per_seed": cases_per_seed,
            "position_bounds": [-10.0, 10.0], "max_abs_velocity": 2.0,
            "dt": 0.5, "requested_acceleration_range": [-4.0, 4.0],
            "alternative_actions": [0.0, -2.0, 2.0],
            "scope": "one-step synthetic state-action evaluation",
        },
        "summary": summary,
        "per_seed": per_seed,
        "limitations": [
            "synthetic independent one-step states, not closed-loop trajectories",
            "constraints are known and deterministic",
            "no model error, sensor noise, adversarial state estimation or hardware",
            "zero post-gate violations in this setup do not establish formal safety",
        ],
    }


if __name__ == "__main__":
    result = run_benchmark()
    output = Path("results/action_gate_10000_cases.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result["summary"], indent=2, sort_keys=True))
