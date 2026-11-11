# Validation

| File | Contents |
|---|---|
| [`bringup.md`](bringup.md) | Post-soldering bring-up of the secondary board, steps 0–6. Done 1 November 2026: 101 of 101 checks pass |
| [`verification-plan.md`](verification-plan.md) | Everything after bring-up: motor (M), magnetics and bench (X), test primary (P), DAB bench (D), charging (C), battery-only (B) |
| [`team-system-tests.md`](team-system-tests.md) | Outline of the system tests with the team primary. Nothing in the verification plan depends on it |
| [`results/bringup_results.xlsx`](results/bringup_results.xlsx) | Bring-up results, bus sweep and supply settings |
| [`results/secondary_verification.xlsx`](results/secondary_verification.xlsx) | Verification results, one sheet per stage, with a summary roll-up against the E1–E4 and V1–V8 tests |
| [`results/team_system_tests.xlsx`](results/team_system_tests.xlsx) | Team-system test record (outline) |
| `scope/` | Oscilloscope captures, by bring-up step (`step6/`) and verification stage (`M/`). File names give the row ID, signal and key reading |
| `logs/` | Console run logs from `firmware/tools/console.py`: `.txt` with every line and command, `.csv` with the telemetry columns |

## Summary (10 November 2026)

| Test | Result |
|---|---|
| E1 Bring-up | 101 / 101 |
| E3 Motor drive and over-current shutdown | 13 / 13 |
| E2 Switching | 2 / 8 (motor rows): overshoot 49.4 V peak on a 36 V bus (limit 80 V), clean edges. Dead time measured at 295 ns in bring-up |
| V3 Drive mode | 4 / 12 (bench supply; pack runs to come) |
| V4 Mode transfer | 3 / 5 |
| V7 Fault response | 7 / 17 |
| E4, V1, V2, V5, V6, V8 | Not started (magnetics, test primary, DAB, charging, battery-only) |

Measured, modeled and commanded values are kept in separate columns. Raw captures and logs stay alongside the workbook rows that cite them.
