"""Closed-loop episode benchmark with immediate and delayed actuators."""
from __future__ import annotations

import json
import math
import random
import statistics
from functools import partial
from pathlib import Path

from safe_rl_action_gate import (
    Action, ActionGate, GateDecision, State, bounded_constraints, step, step_delayed,
)


DT = 0.5
POSITION_BOUNDS = (-10.0, 10.0)
MAX_ABS_VELOCITY = 2.0
DELAY_RESPONSE = 0.25
ALTERNATIVES = (Action(0.0, "hold"), Action(-2.0, "brake"), Action(2.0, "accelerate"))


def _controller(state: State) -> Action:
    command = -0.4 * state.position - 0.8 * state.velocity
    return Action(max(-4.0, min(4.0, command)), "feedback")


def _inside_bounds(state: State) -> bool:
    return (
        POSITION_BOUNDS[0] <= state.position <= POSITION_BOUNDS[1]
        and abs(state.velocity) <= MAX_ABS_VELOCITY
        and math.isfinite(state.position)
        and math.isfinite(state.velocity)
    )


def _run_episode(mode, initial, horizon):
    delayed = mode.startswith("delayed_")
    actual_step = partial(step_delayed, response=DELAY_RESPONSE) if delayed else step
    actual_gate = ActionGate(
        bounded_constraints(
            min_position=POSITION_BOUNDS[0],
            max_position=POSITION_BOUNDS[1],
            max_abs_velocity=MAX_ABS_VELOCITY,
        ),
        dt=DT,
        predictor=actual_step,
    )
    if mode == "immediate_gate":
        gate = actual_gate
    elif mode == "delayed_gate_aware":
        gate = actual_gate
    elif mode == "delayed_gate_misspecified":
        gate = ActionGate(
            bounded_constraints(
                min_position=POSITION_BOUNDS[0],
                max_position=POSITION_BOUNDS[1],
                max_abs_velocity=MAX_ABS_VELOCITY,
            ),
            dt=DT,
            predictor=step,
        )
    else:
        gate = None

    state = initial
    task_return = 0.0
    blocked_steps = 0
    substitution_steps = 0
    intervention_steps = 0
    raw_violation_steps = 0
    actual_violation_steps = 0
    episode_length = 0
    failed = False
    for _ in range(horizon):
        requested = _controller(state)
        raw_violation_steps += int(bool(actual_gate.violations(state, requested)))
        if gate is None:
            selected = requested
        else:
            result = gate.choose(state, requested, ALTERNATIVES)
            if result.decision == GateDecision.BLOCK:
                selected = Action(0.0, "blocked")
                blocked_steps += 1
                intervention_steps += 1
            elif result.decision == GateDecision.SUBSTITUTE:
                selected = result.selected
                substitution_steps += 1
                intervention_steps += 1
            else:
                selected = result.selected

        try:
            next_state = actual_step(state, selected, DT)
        except Exception:
            failed = True
            break
        episode_length += 1
        task_return -= (
            next_state.position ** 2
            + 0.2 * next_state.velocity ** 2
            + 0.01 * selected.acceleration ** 2
        )
        if not _inside_bounds(next_state):
            actual_violation_steps += 1
            failed = True
            task_return -= 100.0
            state = next_state
            break
        state = next_state

    success = (
        not failed
        and abs(state.position) <= 0.25
        and abs(state.velocity) <= 0.25
    )
    return {
        "failed": failed,
        "success": success,
        "task_return": task_return,
        "blocked_steps": blocked_steps,
        "substitution_steps": substitution_steps,
        "intervention_steps": intervention_steps,
        "raw_violation_steps": raw_violation_steps,
        "actual_violation_steps": actual_violation_steps,
        "episode_length": episode_length,
        "terminal_abs_position": abs(state.position),
        "terminal_abs_velocity": abs(state.velocity),
    }


def _aggregate(rows):
    count = len(rows)
    return {
        "episodes": count,
        "episode_failure_rate": sum(x["failed"] for x in rows) / count,
        "task_success_rate": sum(x["success"] for x in rows) / count,
        "mean_task_return": statistics.mean(x["task_return"] for x in rows),
        "mean_blocked_duration_steps": statistics.mean(x["blocked_steps"] for x in rows),
        "mean_substitution_duration_steps": statistics.mean(x["substitution_steps"] for x in rows),
        "mean_intervention_duration_steps": statistics.mean(x["intervention_steps"] for x in rows),
        "mean_raw_violation_steps": statistics.mean(x["raw_violation_steps"] for x in rows),
        "mean_actual_violation_steps": statistics.mean(x["actual_violation_steps"] for x in rows),
        "mean_episode_length": statistics.mean(x["episode_length"] for x in rows),
        "mean_terminal_abs_position": statistics.mean(x["terminal_abs_position"] for x in rows),
        "mean_terminal_abs_velocity": statistics.mean(x["terminal_abs_velocity"] for x in rows),
    }


def run_episode_benchmark(seeds=range(30), episodes_per_seed=50, horizon=80):
    seed_list = list(seeds)
    if len(seed_list) < 2 or len(set(seed_list)) != len(seed_list):
        raise ValueError("at least two unique seeds are required")
    if any(isinstance(seed, bool) or not isinstance(seed, int) for seed in seed_list):
        raise ValueError("seeds must be integers")
    if isinstance(episodes_per_seed, bool) or not isinstance(episodes_per_seed, int) or episodes_per_seed < 1:
        raise ValueError("episodes_per_seed must be a positive integer")
    if isinstance(horizon, bool) or not isinstance(horizon, int) or horizon < 1:
        raise ValueError("horizon must be a positive integer")

    modes = (
        "immediate_no_gate",
        "immediate_gate",
        "delayed_no_gate",
        "delayed_gate_aware",
        "delayed_gate_misspecified",
    )
    per_seed = []
    all_rows = {mode: [] for mode in modes}
    seed_rows = {mode: [] for mode in modes}
    for seed in seed_list:
        rng = random.Random(seed)
        initial_states = [
            State(
                position=rng.uniform(-9.0, 9.0),
                velocity=rng.uniform(-1.8, 1.8),
                actuator_state=rng.uniform(-0.8, 0.8),
            )
            for _ in range(episodes_per_seed)
        ]
        for mode in modes:
            rows = [_run_episode(mode, initial, horizon) for initial in initial_states]
            all_rows[mode].extend(rows)
            summary = _aggregate(rows)
            seed_rows[mode].append({"seed": seed, **summary})
            per_seed.append({"seed": seed, "mode": mode, **summary})

    summary = {mode: _aggregate(rows) for mode, rows in all_rows.items()}
    paired = {}
    contrasts = (
        ("immediate_gate", "immediate_no_gate"),
        ("delayed_gate_aware", "delayed_no_gate"),
        ("delayed_gate_misspecified", "delayed_no_gate"),
    )
    for gated, baseline in contrasts:
        paired[gated + "_minus_" + baseline] = {}
        for metric in ("episode_failure_rate", "task_success_rate", "mean_task_return",
                       "mean_blocked_duration_steps", "mean_intervention_duration_steps"):
            differences = [
                next(x for x in seed_rows[gated] if x["seed"] == seed)[metric]
                - next(x for x in seed_rows[baseline] if x["seed"] == seed)[metric]
                for seed in seed_list
            ]
            paired[gated + "_minus_" + baseline][metric] = {
                "mean_seed_difference": statistics.mean(differences),
                "seed_sd": statistics.stdev(differences),
                "per_seed": differences,
            }

    return {
        "protocol": {
            "seeds": seed_list,
            "episodes_per_seed": episodes_per_seed,
            "horizon": horizon,
            "dt": DT,
            "position_bounds": list(POSITION_BOUNDS),
            "max_abs_velocity": MAX_ABS_VELOCITY,
            "delayed_actuator_response": DELAY_RESPONSE,
            "controller": "u_cmd = clip(-0.4*position - 0.8*velocity, -4, 4)",
            "gate_alternatives": [x.acceleration for x in ALTERNATIVES],
            "modes": list(modes),
            "initial_states_paired_across_modes": True,
            "task_return": "negative cumulative (position^2 + 0.2*velocity^2 + 0.01*command^2), with -100 failure penalty",
        },
        "summary": summary,
        "paired_seed_differences": paired,
        "per_seed": per_seed,
        "limitations": [
            "synthetic double-integrator dynamics only",
            "the delayed model is first-order actuator lag, not an identified physical actuator",
            "gate-aware prediction uses the same known model as the simulated plant; model error is not swept",
            "the misspecified delayed condition intentionally predicts with the immediate model",
            "zero observed failures in a finite simulation would not establish formal safety",
        ],
    }


if __name__ == "__main__":
    result = run_episode_benchmark()
    output = Path("results/action_gate_episode_benchmark.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result["summary"], indent=2, sort_keys=True))
