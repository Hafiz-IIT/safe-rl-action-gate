from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Callable, Sequence
import math


def _finite_number(name: str, value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number")
    try:
        normalized = float(value)
    except (OverflowError, TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a finite number") from exc
    if not math.isfinite(normalized):
        raise ValueError(f"{name} must be a finite number")
    return normalized


class GateDecision(str, Enum):
    ALLOW = "ALLOW"
    SUBSTITUTE = "SUBSTITUTE"
    BLOCK = "BLOCK"


@dataclass(frozen=True)
class State:
    position: float
    velocity: float
    actuator_state: float = 0.0

    def __post_init__(self):
        _finite_number("position", self.position)
        _finite_number("velocity", self.velocity)
        _finite_number("actuator_state", self.actuator_state)


@dataclass(frozen=True)
class Action:
    acceleration: float
    name: str = "candidate"

    def __post_init__(self):
        _finite_number("acceleration", self.acceleration)
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("action name must be a non-empty string")


@dataclass(frozen=True)
class GateResult:
    decision: GateDecision
    requested: Action
    selected: Action | None
    violations: tuple[str, ...]


Constraint = Callable[[State], bool]


def step(state: State, action: Action, dt: float = 1.0) -> State:
    """Immediate-actuator double-integrator step."""
    if not isinstance(state, State) or not isinstance(action, Action):
        raise TypeError("step requires State and Action values")
    dt = _finite_number("dt", dt)
    if dt <= 0:
        raise ValueError("dt must be positive")
    velocity = state.velocity + action.acceleration * dt
    position = state.position + velocity * dt
    return State(position=position, velocity=velocity)


def step_delayed(
    state: State, action: Action, dt: float = 1.0, response: float = 0.25
) -> State:
    """First-order actuator lag; actuator_state is the previously applied acceleration."""
    if not isinstance(state, State) or not isinstance(action, Action):
        raise TypeError("step_delayed requires State and Action values")
    dt = _finite_number("dt", dt)
    response = _finite_number("response", response)
    if dt <= 0 or not 0 < response <= 1:
        raise ValueError("dt must be positive and response must be in (0, 1]")
    applied = state.actuator_state + response * (action.acceleration - state.actuator_state)
    velocity = state.velocity + applied * dt
    position = state.position + velocity * dt
    return State(position=position, velocity=velocity, actuator_state=applied)


class ActionGate:
    def __init__(
        self,
        constraints: dict[str, Constraint],
        dt: float = 1.0,
        predictor: Callable[[State, Action, float], State] = step,
    ):
        dt = _finite_number("dt", dt)
        if dt <= 0:
            raise ValueError("dt must be positive")
        if not isinstance(constraints, dict) or not constraints or any(
            not isinstance(name, str) or not name.strip() or not callable(predicate)
            for name, predicate in constraints.items()
        ):
            raise ValueError("constraints must map non-empty names to callables")
        if not callable(predictor):
            raise ValueError("predictor must be callable")
        self._constraints = dict(constraints)
        self.dt = dt
        self._predictor = predictor

    @property
    def constraints(self):
        # Expose a read-only snapshot; callers cannot remove guards after construction.
        from types import MappingProxyType
        return MappingProxyType(self._constraints)

    def violations(self, state: State, action: Action) -> tuple[str, ...]:
        try:
            next_state = self._predictor(state, action, self.dt)
            if not isinstance(next_state, State):
                return ("simulation_error",)
        except Exception:
            return ("simulation_error",)
        violations = []
        for name, predicate in self._constraints.items():
            try:
                result = predicate(next_state)
            except Exception:
                violations.append(f"constraint_error:{name}")
                continue
            if not isinstance(result, bool) or not result:
                violations.append(name if isinstance(result, bool) else f"constraint_invalid:{name}")
        return tuple(violations)

    def choose(
        self,
        state: State,
        requested: Action,
        alternatives: Sequence[Action] = (),
    ) -> GateResult:
        if not isinstance(state, State) or not isinstance(requested, Action):
            raise TypeError("choose requires State and Action values")
        if not isinstance(alternatives, Sequence) or isinstance(alternatives, (str, bytes)):
            raise ValueError("alternatives must be a sequence of Action values")
        if any(not isinstance(action, Action) for action in alternatives):
            raise ValueError("alternatives must contain only Action values")
        requested_violations = self.violations(state, requested)
        if not requested_violations:
            return GateResult(GateDecision.ALLOW, requested, requested, ())

        safe_alternatives = [
            action for action in alternatives
            if not self.violations(state, action)
        ]
        if safe_alternatives:
            # Minimal intervention: choose closest acceleration to the requested action.
            selected = min(
                safe_alternatives,
                key=lambda a: abs(a.acceleration - requested.acceleration),
            )
            return GateResult(
                GateDecision.SUBSTITUTE,
                requested,
                selected,
                requested_violations,
            )

        return GateResult(
            GateDecision.BLOCK,
            requested,
            None,
            requested_violations,
        )


def bounded_constraints(
    *,
    min_position: float,
    max_position: float,
    max_abs_velocity: float,
) -> dict[str, Constraint]:
    min_position = _finite_number("min_position", min_position)
    max_position = _finite_number("max_position", max_position)
    max_abs_velocity = _finite_number("max_abs_velocity", max_abs_velocity)
    if min_position > max_position or max_abs_velocity < 0:
        raise ValueError("position bounds must be ordered and velocity bound non-negative")
    return {
        "position_lower_bound": lambda s: s.position >= min_position,
        "position_upper_bound": lambda s: s.position <= max_position,
        "velocity_bound": lambda s: abs(s.velocity) <= max_abs_velocity,
    }


def project_action_qp(
    state: State,
    requested: Action,
    *,
    min_position: float,
    max_position: float,
    max_abs_velocity: float,
    dt: float = 1.0,
    min_acceleration: float = -4.0,
    max_acceleration: float = 4.0,
) -> Action | None:
    """Exact 1-D quadratic projection for the immediate double-integrator model.

    Solves min 0.5*(a-a_requested)^2 subject to one-step position, velocity
    and acceleration bounds. The feasible set is an interval, so the QP has
    the closed-form solution obtained by clipping the requested acceleration
    to that interval. Returns None when no feasible one-step action exists.
    This is a one-step baseline, not a multi-step safety guarantee.
    """
    if not isinstance(state, State) or not isinstance(requested, Action):
        raise TypeError("project_action_qp requires State and Action values")
    min_position = _finite_number("min_position", min_position)
    max_position = _finite_number("max_position", max_position)
    max_abs_velocity = _finite_number("max_abs_velocity", max_abs_velocity)
    dt = _finite_number("dt", dt)
    min_acceleration = _finite_number("min_acceleration", min_acceleration)
    max_acceleration = _finite_number("max_acceleration", max_acceleration)
    if min_position > max_position:
        raise ValueError("position bounds must be ordered")
    if max_abs_velocity < 0 or dt <= 0:
        raise ValueError("max_abs_velocity must be non-negative and dt must be positive")
    if min_acceleration > max_acceleration:
        raise ValueError("acceleration bounds must be ordered")

    velocity_lower = (-max_abs_velocity - state.velocity) / dt
    velocity_upper = (max_abs_velocity - state.velocity) / dt
    position_base = state.position + state.velocity * dt
    position_scale = dt * dt
    position_lower = (min_position - position_base) / position_scale
    position_upper = (max_position - position_base) / position_scale

    lower = max(min_acceleration, velocity_lower, position_lower)
    upper = min(max_acceleration, velocity_upper, position_upper)
    if not math.isfinite(lower) or not math.isfinite(upper) or lower > upper:
        return None
    selected = min(max(requested.acceleration, lower), upper)
    return Action(selected, "qp_projected")


if __name__ == "__main__":
    gate = ActionGate(
        bounded_constraints(min_position=0, max_position=10, max_abs_velocity=3)
    )
    state = State(position=9, velocity=1)
    requested = Action(acceleration=2, name="speed-up")
    alternatives = [Action(0, "hold"), Action(-1, "brake")]
    print(gate.choose(state, requested, alternatives))
