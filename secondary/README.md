# Secondary side

Connor Cottongame. The battery-side board, which serves as both the scooter's motor drive and the charger's active rectifier, together with its C2000 firmware.

![Rev N secondary board](docs/figures/secondary_board_labeled.png)

## What it does

- **Drive mode:** Hall-sensored six-step drive of the hub motor from the 10S Li-ion pack (30–42 V), with a PI current loop of up to 5 A and coast stop.
- **Charge mode:** two mode relays move legs A and B from the motor to the transformer. A second copy of this board, built as the primary bridge, is used for bench tests; together with a 1:1 transformer they form a single-phase-shift DAB running about 70 W at 40 V / 38 V and 100 kHz.
- **Protection:** comparator (CMPSS) trips on the leg, battery and bus signals stop every bridge in hardware, independent of the control loop.
- **Controller:** TI F28P65x LaunchPad over the 40-pin ribbon, powered from the board, so the system runs from the pack alone.

## Status (11 November 2026)

| Stage | Result |
|---|---|
| PCB (Rev N: 4 layers, 100 × 100 mm, hand-soldered) | Built |
| Bring-up | 101 of 101 checks pass (1 Nov) |
| Motor drive and over-current protection | 13 of 13 tests pass. Closed-loop run in both directions; peak start-up phase current 2.51 A at a 1 A command; control ISR 6.48 µs of a 50 µs budget; leg over-current trip from start to PWM off in 0.81 ms or less (limit 1 ms) |
| Mode transfer interlocks | 3 of 5 pass |
| Magnetics, test primary, DAB bench, charging, battery-only | In progress; see the [verification plan](validation/verification-plan.md) |

## Contents

| Path | Contents |
|---|---|
| [`docs/design-baseline.md`](docs/design-baseline.md) | Scope, ratings, selected parts, ribbon pin map, open items |
| [`docs/interface-control.md`](docs/interface-control.md) | Board connectors, LaunchPad wiring for both boards, pin and CMPSS assignment, bench set-ups |
| [`docs/ai-use.md`](docs/ai-use.md) | How I used AI on this subsystem |
| [`docs/presentations/`](docs/presentations/) | Final presentation slides |
| [`hardware/`](hardware/README.md) | Rev N KiCad project, libraries, BOM, fabrication outputs, checker scripts. The same PCB builds the secondary and the DAB test primary |
| [`firmware/`](firmware/README.md) | Bare-metal C2000 CPU1 firmware and the serial console / run logger |
| [`simulation/`](simulation/README.md) | Ideal SPS DAB model in PLECS |
| [`validation/`](validation/README.md) | Bring-up and verification procedures, result workbooks, scope captures, run logs |

## Quick start

Firmware (TI C2000 compiler and C2000Ware 26.02; paths are set in `firmware/Makefile`):

```bash
make -C secondary/firmware load-flash
```

```bash
python3 secondary/firmware/tools/console.py --note "what this run is"
```

Schematic regression check:

```bash
python3 secondary/hardware/tools/check_schematic.py
```
