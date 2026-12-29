# Status

## Implemented
- one-step predictive action gate with ALLOW / SUBSTITUTE / BLOCK
- bounded position/velocity constraints and minimal-intervention alternatives
- fail-closed handling for simulation and constraint errors
- configurable prediction function, including first-order delayed-actuator dynamics
- 10,000-case one-step synthetic benchmark
- 30-seed closed-loop episode benchmark: 50 episodes per seed, five gate/plant modes
- episode failure, task return, blocked duration and intervention duration metrics
- exact closed-form one-step scalar QP projection helper with infeasibility handling
- matched one-step QP-versus-discrete-alternative benchmark runner; CI execution and artifact publication configured
- deterministic tests and CI artifact outputs

## Executed results

**One-step benchmark:** 10,000 cases; 3,986 raw violations; 3,836 substitutions; 150 blocks; zero post-gate violations and zero false blocks.

**Closed-loop episodes:** 1,500 episodes per mode.
- Immediate plant: failure rate fell from 36.07% without a gate to 0% with the correctly specified immediate predictor; success rose from 63.93% to 100%.
- Delayed plant: no-gate failure rate was 51.87%; the delay-aware gate reduced it to 23.73% and raised task success from 29.93% to 52.20%, but did not eliminate failures.
- Delayed plant with an intentionally misspecified immediate predictor: failure rate was 48.53%, with no blocked steps. This does not establish robust safety under model mismatch.

See [CI run 52157291399](https://github.com/Hafiz-IIT/safe-rl-action-gate/actions/runs/52157291399).

## Evidence boundary
The delayed actuator is a synthetic first-order lag model. Gate-aware prediction assumes the delay model is known; the misspecified condition intentionally uses the immediate predictor on the delayed plant. Finite simulation is not formal safety verification, hardware validation or a real robotics deployment.


## Matched one-step QP comparison

CI run [52601130936](https://github.com/Hafiz-IIT/safe-rl-action-gate/actions/runs/52601130936) evaluated 30 seeds × 200 paired synthetic state/action cases. The discrete-alternative gate blocked 100/6,000 and substituted 2,310/6,000. The analytic QP projection was feasible in 5,974/6,000 (99.57%), with 26 infeasible cases and zero observed post-projection violations among feasible projections. Mean absolute intervention was 0.818 acceleration units for QP versus 1.129 for the discrete alternatives. This is a one-step comparison under the exact immediate model, not a closed-loop safety result.
