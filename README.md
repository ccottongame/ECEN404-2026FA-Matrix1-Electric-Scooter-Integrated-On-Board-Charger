# IOBC: integrated onboard battery charger, secondary board

An electric-scooter power board whose three-phase motor inverter is reused as one bridge of a dual-active-bridge (DAB) battery charger. This is a Texas A&M ECEN 403/404 capstone project, Fall 2026.

![Rev N secondary board](docs/figures/secondary_board_labeled.png)

## What it does

- **Drive mode:** Hall-sensored six-step drive of the scooter hub motor from the 10S Li-ion pack (30–42 V), with a PI current loop of up to 5 A and coast stop.
- **Charge mode:** two mode relays move legs A and B from the motor to a 1:1 transformer. Together with a second copy of the board acting as the primary, they form a single-phase-shift DAB: about 70 W at 40 V / 38 V and 100 kHz.
- **Protection:** comparator (CMPSS) trips on the leg, battery and bus signals stop every bridge in hardware, independent of the control loop.
- **Controller:** TI F28P65x LaunchPad over a 40-pin ribbon, powered from the board, so the system runs from the pack alone.

## Status (10 November 2026)

| Stage | Result |
|---|---|
| PCB (Rev N: 4 layers, 100 × 100 mm, hand-soldered) | Built |
| Bring-up | 101 of 101 checks pass (1 Nov) |
| Motor drive and over-current protection | 13 of 13 tests pass. Closed-loop run in both directions; peak start-up phase current 2.51 A at a 1 A command; control ISR 6.48 µs of a 50 µs budget; leg over-current trip from start to PWM off in 0.81 ms or less (limit 1 ms) |
| Mode transfer interlocks | 3 of 5 pass |
| Magnetics, test primary, DAB bench, charging, battery-only | In progress; see the [verification plan](validation/verification-plan.md) |

Live results are in [`validation/results/secondary_verification.xlsx`](validation/results/secondary_verification.xlsx).

## Repository layout

| Path | Contents |
|---|---|
| [`docs/`](docs/README.md) | Design baseline, interface control (ribbon, LaunchPad wiring, bench set-ups), execution plan, [how I used AI](docs/ai-use.md), figures, presentation |
| [`hardware/secondary/`](hardware/secondary/README.md) | Rev N KiCad project, libraries, BOM, fabrication outputs and checker scripts. The same PCB builds the secondary and the DAB primary |
| [`firmware/`](firmware/README.md) | Bare-metal C2000 CPU1 firmware (Makefile, C2000Ware driverlib) and the serial console / run logger |
| [`simulation/dab/`](simulation/dab/README.md) | Ideal SPS DAB model in PLECS |
| [`analysis/`](analysis/sps_stress.py) | Analytical SPS power and current calculator |
| [`validation/`](validation/README.md) | Bring-up and verification procedures, result workbooks, scope captures and run logs |

## Quick start

Firmware (TI C2000 compiler and C2000Ware 26.02; paths set in `firmware/Makefile`):

```bash
make -C firmware load-flash
```

```bash
python3 firmware/tools/console.py --note "what this run is"
```

Schematic regression check:

```bash
python3 hardware/secondary/tools/check_schematic.py
```

## Background

The topology follows the integrated-charger concept in *A New Integrated Onboard Battery Charger for Electric Scooters* (IEEE). The datasheets and application notes used during design are not redistributed here.
