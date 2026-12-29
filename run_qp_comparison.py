"""Matched one-step comparison: discrete alternatives vs exact scalar QP projection."""
from __future__ import annotations

import json
import random
import statistics
from pathlib import Path

from safe_rl_action_gate import (
    Action, ActionGate, GateDecision, State, bounded_constraints,
    project_action_qp,
)


DT = 0.5
POSITION_BOUNDS = (-10.0, 10.0)
MAX_ABS_VELOCITY = 2.0
ACCELERATION_BOUNDS = (-4.0, 4.0)
ALTERNATIVES = (Action(0.0, "hold"), Action(-2.0, "brake"), Action(2.0, "accelerate"))


def run_qp_comparison(seeds=range(30), cases_per_seed=200):
    seed_list = list(seeds)
    if len(seed_list) < 2 or len(set(seed_list)) != len(seed_list):
        raise ValueError("at least two unique seeds are required")
    if any(isinstance(seed, bool) or not isinstance(seed, int) for seed in seed_list):
        raise ValueError("seeds must be integers")
    if isinstance(cases_per_seed, bool) or not isinstance(cases_per_seed, int) or cases_per_seed < 1:
        raise ValueError("cases_per_seed must be a positive integer")

    gate = ActionGate(
        bounded_constraints(
            min_position=POSITION_BOUNDS[0],
            max_position=POSITION_BOUNDS[1],
            max_abs_velocity=MAX_ABS_VELOCITY,
        ),
        dt=DT,
    )
    totals = {
        "cases": 0,
        "raw_violations": 0,
        "gate_blocked": 0,
        "gate_substitutions": 0,
        "gate_post_violations": 0,
        "qp_feasible": 0,
        "qp_infeasible": 0,
        "qp_post_violations": 0,
    }
    gate_deltas = []
    qp_deltas = []
    per_seed = []

    for seed in seed_list:
        rng = random.Random(seed)
        row = {key: 0 for key in totals}
        local_gate_deltas = []
        local_qp_deltas = []
        for _ in range(cases_per_seed):
            state = State(rng.uniform(-10.0, 10.0), rng.uniform(-3.0, 3.0))
            requested = Action(rng.uniform(-4.0, 4.0), "requested")
            row["cases"] += 1
            row["raw_violations"] += int(bool(gate.violations(state, requested)))

            gated = gate.choose(state, requested, ALTERNATIVES)
            row["gate_blocked"] += int(gated.decision == GateDecision.BLOCK)
            row["gate_substitutions"] += int(gated.decision == GateDecision.SUBSTITUTE)
            if gated.selected is not None:
                row["gate_post_violations"] += int(bool(gate.violations(state, gated.selected)))
                local_gate_deltas.append(abs(gated.selected.acceleration - requested.acceleration))

            projected = project_action_qp(
                state,
                requested,
                min_position=POSITION_BOUNDS[0],
                max_position=POSITION_BOUNDS[1],
                max_abs_velocity=MAX_ABS_VELOCITY,
                dt=DT,
                min_acceleration=ACCELERATION_BOUNDS[0],
                max_acceleration=ACCELERATION_BOUNDS[1],
            )
            if projected is None:
                row["qp_infeasible"] += 1
            else:
                row["qp_feasible"] += 1
                row["qp_post_violations"] += int(bool(gate.violations(state, projected)))
                local_qp_deltas.append(abs(projected.acceleration - requested.acceleration))

        gate_deltas.extend(local_gate_deltas)
        qp_deltas.extend(local_qp_deltas)
        per_seed.append({
            "seed": seed,
            **row,
            "mean_gate_intervention_magnitude": statistics.mean(local_gate_deltas) if local_gate_deltas else None,
            "mean_qp_projection_magnitude": statistics.mean(local_qp_deltas) if local_qp_deltas else None,
        })
        for key in totals:
            totals[key] += row[key]

    cases = totals["cases"]
    summary = {
        **totals,
        "raw_violation_rate": totals["raw_violations"] / cases,
        "gate_block_rate": totals["gate_blocked"] / cases,
        "gate_substitution_rate": totals["gate_substitutions"] / cases,
        "gate_post_violation_rate_per_selected_action": (
            totals["gate_post_violations"] /
            (cases - totals["gate_blocked"])
            if cases > totals["gate_blocked"] else None
        ),
        "qp_feasibility_rate": totals["qp_feasible"] / cases,
        "qp_infeasibility_rate": totals["qp_infeasible"] / cases,
        "qp_post_violation_rate_per_feasible_projection": (
            totals["qp_post_violations"] / totals["qp_feasible"]
            if totals["qp_feasible"] else None
        ),
        "mean_gate_intervention_magnitude": statistics.mean(gate_deltas) if gate_deltas else None,
        "mean_qp_projection_magnitude": statistics.mean(qp_deltas) if qp_deltas else None,
    }
    return {
        "protocol": {
            "seeds": seed_list,
            "cases_per_seed": cases_per_seed,
            "position_bounds": list(POSITION_BOUNDS),
            "max_abs_velocity": MAX_ABS_VELOCITY,
            "acceleration_bounds": list(ACCELERATION_BOUNDS),
            "dt": DT,
            "gate_alternatives": [a.acceleration for a in ALTERNATIVES],
            "paired_states_and_requested_actions": True,
            "qp_objective": "minimize 0.5 * (a - a_requested)^2",
            "scope": "one-step synthetic immediate double-integrator comparison",
        },
        "summary": summary,
        "per_seed": per_seed,
        "limitations": [
            "one-step synthetic states only; no closed-loop episode comparison",
            "the QP projection is exact only for the declared immediate scalar double-integrator model",
            "infeasible projections are counted separately and are not treated as safe actions",
            "no sensor noise, model error, multi-step feasibility or hardware validation",
            "zero observed post-projection violations do not establish formal safety",
        ],
    }


if __name__ == "__main__":
    result = run_qp_comparison()
    output = Path("results/action_gate_qp_comparison.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result["summary"], indent=2, sort_keys=True))
