# Secondary with the team primary: system tests (outline)

These are the team-system versions of V5–V8 from Status Update 5. Record them in [`results/team_system_tests.xlsx`](results/team_system_tests.xlsx).

This plan is deliberately light, and nothing in [`verification-plan.md`](verification-plan.md) depends on it. The bench versions (stages D and C, using the test primary) stand on their own as evidence for E4 and V5–V8.

## Entry conditions

- The bench plan is complete, with stages M, P, D, C and B passed.
- The team primary has passed its own tests at reduced input.
- Ribbon continuity from the team controller to the secondary has been checked against the team ICD; the team board leaves pin 37 unconnected.
- The firmware has been ported to the shared controlCARD: secondary on ePWM3/4/7, using the team pin map.

## Tests

| ID | Covers | Test | Success |
|---|---|---|---|
| T1.1 | V5 | Reduced, isolated AC into the team primary; secondary on the DC load (CV) | Power within 10 % of the model |
| T1.2 | V6 | Wall charge into the pack | ≤ 1.5 A, stops at 41 V |
| T2.1 | V7 | Over-current trip with a lowered limit; AC unplugged mid-charge | Both bridges stop < 1 ms; safe restart |
| T2.2 | V8 | 10 min of full-power charging in the enclosure | All parts under the Thermal limits |
| T2.3 | V3 | Drive mode with the team controller | Wheel spins, ≤ 5 A |

Agree the set-ups, limits and AC isolation with the team before any powered run.

The stretch AC–DC front end in the [execution plan](../docs/execution-plan.md) can feed the test primary for the same tests.
