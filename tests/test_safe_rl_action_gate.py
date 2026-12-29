import unittest

from safe_rl_action_gate import (
    Action,
    ActionGate,
    GateDecision,
    State,
    bounded_constraints,
    project_action_qp,
)


class ActionGateTests(unittest.TestCase):
    def setUp(self):
        self.gate = ActionGate(
            bounded_constraints(min_position=0, max_position=10, max_abs_velocity=3)
        )


    def test_qp_projection_returns_closest_feasible_one_step_action(self):
        state = State(9, 1)
        requested = Action(2, "unsafe")
        selected = project_action_qp(
            state, requested, min_position=0, max_position=10,
            max_abs_velocity=3, dt=1, min_acceleration=-4, max_acceleration=4,
        )
        self.assertIsNotNone(selected)
        self.assertAlmostEqual(selected.acceleration, 0.0)
        self.assertEqual(selected.name, "qp_projected")
        next_state = __import__("safe_rl_action_gate").step(state, selected, 1)
        self.assertGreaterEqual(next_state.position, 0)
        self.assertLessEqual(next_state.position, 10)
        self.assertLessEqual(abs(next_state.velocity), 3)

    def test_qp_projection_returns_none_when_one_step_constraints_infeasible(self):
        selected = project_action_qp(
            State(10, 3), Action(2), min_position=0, max_position=10,
            max_abs_velocity=3, dt=1, min_acceleration=-2, max_acceleration=2,
        )
        self.assertIsNone(selected)

    def test_qp_projection_rejects_invalid_bounds(self):
        with self.assertRaises(ValueError):
            project_action_qp(State(0, 0), Action(0), min_position=2, max_position=1, max_abs_velocity=3)
        with self.assertRaises(ValueError):
            project_action_qp(State(0, 0), Action(0), min_position=0, max_position=1, max_abs_velocity=-1)

    def test_empty_constraint_set_is_rejected(self):
        with self.assertRaises(ValueError):
            ActionGate({})

    def test_invalid_numeric_inputs_are_rejected(self):
        with self.assertRaises(ValueError):
            State(float("nan"), 0)
        with self.assertRaises(ValueError):
            Action(1, "")
        with self.assertRaises(ValueError):
            ActionGate(bounded_constraints(min_position=0, max_position=10, max_abs_velocity=3), dt=0)

    def test_simulation_overflow_fails_closed(self):
        gate = ActionGate({"position": lambda state: state.position < 10})
        result = gate.choose(State(1e308, 1e308), Action(1e308))
        self.assertEqual(result.decision, GateDecision.BLOCK)
        self.assertIn("simulation_error", result.violations)

    def test_constraints_cannot_be_mutated_after_gate_construction(self):
        with self.assertRaises((AttributeError, TypeError)):
            self.gate.constraints.clear()
        with self.assertRaises(TypeError):
            self.gate.constraints["bypass"] = lambda state: True
        result = self.gate.choose(State(9, 1), Action(2, "unsafe"))
        self.assertEqual(result.decision, GateDecision.BLOCK)

    def test_extremely_large_integers_are_rejected_as_non_finite(self):
        huge = 10 ** 10000
        with self.assertRaises(ValueError):
            State(huge, 0)
        with self.assertRaises(ValueError):
            Action(huge)
        with self.assertRaises(ValueError):
            bounded_constraints(min_position=0, max_position=huge, max_abs_velocity=3)

    def test_safe_action_allowed(self):
        result = self.gate.choose(State(2, 0), Action(1))
        self.assertEqual(result.decision, GateDecision.ALLOW)

    def test_unsafe_action_substituted(self):
        result = self.gate.choose(
            State(9, 1),
            Action(2, "unsafe"),
            [Action(0, "hold"), Action(-1, "brake")],
        )
        self.assertEqual(result.decision, GateDecision.SUBSTITUTE)
        self.assertEqual(result.selected.name, "hold")

    def test_blocks_when_no_safe_option(self):
        result = self.gate.choose(
            State(9.9, 3),
            Action(2),
            [Action(1), Action(0.5)],
        )
        self.assertEqual(result.decision, GateDecision.BLOCK)
        self.assertIsNone(result.selected)

    def test_non_positive_or_non_finite_dt_is_rejected(self):
        for dt in (0, -1, float("nan"), float("inf")):
            with self.subTest(dt=dt):
                with self.assertRaises(ValueError):
                    ActionGate({}, dt=dt)

    def test_non_finite_state_and_action_are_rejected(self):
        with self.assertRaises(ValueError):
            State(float("nan"), 0)
        with self.assertRaises(ValueError):
            Action(float("inf"))

    def test_invalid_bounds_are_rejected(self):
        with self.assertRaises(ValueError):
            bounded_constraints(min_position=5, max_position=1, max_abs_velocity=3)
        with self.assertRaises(ValueError):
            bounded_constraints(min_position=0, max_position=10, max_abs_velocity=float("inf"))

    def test_constraints_cannot_be_removed_through_original_mapping(self):
        constraints = bounded_constraints(min_position=0, max_position=10, max_abs_velocity=2)
        gate = ActionGate(constraints)
        constraints.clear()
        result = gate.choose(State(9, 0), Action(2), [Action(0)])
        self.assertEqual(result.decision, GateDecision.SUBSTITUTE)

    def test_constraint_exception_fails_closed(self):
        gate = ActionGate({"sensor_guard": lambda state: 1 / 0})
        result = gate.choose(State(0, 0), Action(0))
        self.assertEqual(result.decision, GateDecision.BLOCK)
        self.assertEqual(result.violations, ("constraint_error:sensor_guard",))

    def test_non_boolean_constraint_result_fails_closed(self):
        gate = ActionGate({"invalid_guard": lambda state: 1})
        result = gate.choose(State(0, 0), Action(0))
        self.assertEqual(result.decision, GateDecision.BLOCK)
        self.assertEqual(result.violations, ("constraint_invalid:invalid_guard",))


if __name__ == "__main__":
    unittest.main()
