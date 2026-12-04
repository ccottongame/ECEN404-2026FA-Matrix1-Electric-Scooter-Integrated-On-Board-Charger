# Validation

| File | Contents |
|---|---|
| [`bringup.md`](bringup.md) | Post-soldering bring-up of the secondary board, steps 0–6. Done 1 November 2026: 101 of 101 checks pass |
| [`verification-plan.md`](verification-plan.md) | Everything after bring-up: motor (M), magnetics and bench (X), test primary (P), DAB bench (D), charging (C), battery-only (B) |
| [`results/bringup_results.xlsx`](results/bringup_results.xlsx) | Bring-up results, bus sweep and supply settings |
| [`results/secondary_verification.xlsx`](results/secondary_verification.xlsx) | Verification results, one sheet per stage, with a summary roll-up against the E1–E4 and V1–V8 tests |
| `scope/` | Oscilloscope captures, by bring-up step (`step6/`) and verification stage (`M/`). File names give the row ID, signal and key reading |
| `logs/` | Console run logs from `secondary/firmware/tools/console.py`: `.txt` with every line and command, `.csv` with the telemetry columns. `*_demo.*` are the two final-demo runs on 3 December |
| [`pil/`](pil/) | Processor-in-the-loop charging runs from `secondary/firmware/tools/hil_run.py`: a `.md` record with the M1–M7 results, the full console `.txt`, and line-cycle and charge-cycle plots. Three configurations: `120V` (3.25:1, 6 µH assumed), `120V_15uH`, `60V` (1:1 prototype) |
| [`theory/`](theory/) | SPS (as in the firmware) vs minimum-RMS TPS from Huang et al. (INTELEC 2024), over one line cycle: `sps_vs_tps.py`, `paper_compare.py` (also the THD of the PIL line current), `l_sweep.py` (peak and RMS current vs transfer inductance), `tps_check.py` (checks the paper's waveform convention). Run each from inside `theory/` |

## Summary (3 December 2026)

| Test | Result |
|---|---|
| E1 Bring-up | 101 / 101 |
| E3 Motor drive and over-current shutdown | 13 / 13 |
| E2 Switching | 2 / 8 (motor rows): overshoot 49.4 V peak on a 36 V bus (limit 80 V), clean edges. Dead time measured at 295 ns in bring-up (`scope/step6/6D1_*`) |
| V3 Drive mode | 4 / 12 (bench supply; pack runs to come) |
| V4 Mode transfer | 3 / 5 |
| V7 Fault response | 7 / 17 |
| Charging control (PIL) | 7 / 7 in each of three configurations (21 / 21): PF 0.9998 vs 0.887 with fixed phase, CC 1.49 A, stop 39.91 V in 68 s, ISR 8.56 µs |
| E4, V1, V2, V5, V6, V8 | Not run on hardware: charging power needs the integrated matrix primary |

Measured, modeled and commanded values are kept in separate columns. Raw captures and logs stay alongside the workbook rows that cite them.
