# Secondary side

Connor Cottongame. The battery-side board, which serves as both the scooter's motor drive and the charger's active rectifier, together with its C2000 firmware.

![Rev N secondary board](docs/figures/secondary_board_labeled.png)

## What it does

- **Drive mode:** Hall-sensored six-step drive of the hub motor from the 10S Li-ion pack (30–42 V), with a PI current loop of up to 5 A and coast stop.
- **Charge mode:** two mode relays move legs A and B from the motor to the transformer, where they act as the secondary bridge of a single-phase-shift DAB fed by the team's matrix converter. The phase shift is set every 50 µs in step with the line voltage, so the line current is sinusoidal and in phase; a PI loop on the battery current gives constant current at 1.5 A, tapering to a 40 V stop.
- **Protection:** comparator (CMPSS) trips on the leg, battery and bus signals stop every bridge in hardware, independent of the control loop.
- **Controller:** TI F28P65x LaunchPad over the 40-pin ribbon, powered from the board, so the system runs from the pack alone.

## Status (3 December 2026, final demo)

| Stage | Result |
|---|---|
| PCB (Rev N: 4 layers, 100 × 100 mm, hand-soldered) | Built |
| Bring-up | 101 of 101 checks pass (1 Nov). Dead time 295 ns (300 ns set); switch node 49.4 V peak on a 36 V bus under motor load (100 V parts) |
| Motor drive and over-current protection | 13 of 13 tests pass. Closed-loop run in both directions; peak start-up phase current 2.51 A at a 1 A command; control ISR 6.48 µs of a 50 µs budget; leg over-current trip from start to PWM off in 0.81 ms or less (limit 1 ms) |
| Mode-relay interlock | `mode d` refused while running and while the wheel coasts, accepted after 0.5 s still; repeated live at the final demo (3 Dec) |
| Charging control (processor-in-the-loop) | 7 of 7 tests pass in each of three configurations (120 V with 6 µH and 15 µH, 60 V prototype): power factor 0.9998 against 0.887 with the phase held fixed, CC 1.49 A for a 1.5 A command, stop at 39.91 V, line-loss and reversed-transformer faults, relay interlock while charging, ISR 8.56 µs. See [`validation/pil/`](validation/pil/) |
| Charging on hardware | Needs the integrated matrix primary; not run |

## Contents

| Path | Contents |
|---|---|
| [`docs/design-baseline.md`](docs/design-baseline.md) | Scope, ratings, selected parts, ribbon pin map, open items |
| [`docs/interface-control.md`](docs/interface-control.md) | Board connectors, LaunchPad wiring for both boards, pin and CMPSS assignment, bench set-ups |
| [`docs/ai-use.md`](docs/ai-use.md) | How I used AI on this subsystem |
| [`docs/presentations/`](docs/presentations/) | Final presentation (11 Nov) and final demo (3 Dec) slides |
| [`docs/media/`](docs/media/) | Board and bench photos; videos of the motor running from the board |
| [`hardware/`](hardware/README.md) | Rev N KiCad project, libraries, BOM, fabrication outputs, checker scripts. The same PCB builds the secondary and the DAB test primary |
| [`firmware/`](firmware/README.md) | Bare-metal C2000 CPU1 firmware and the serial console / run logger |
| [`simulation/`](simulation/README.md) | Ideal SPS DAB model in PLECS |
| [`validation/`](validation/README.md) | Bring-up and verification procedures, result workbooks, scope captures, run logs, processor-in-the-loop charging results, SPS vs TPS analysis |

## Quick start

Firmware (TI C2000 compiler and C2000Ware 26.02; paths are set in `firmware/Makefile`):

```bash
make -C secondary/firmware load-flash
```

```bash
python3 secondary/firmware/tools/console.py --note "what this run is"
```

Processor-in-the-loop charging test (LaunchPad on USB, board not needed; a reset restores the flash image):

```bash
make -C secondary/firmware load-hil
```

```bash
python3 secondary/firmware/tools/hil_run.py
```

Schematic regression check:

```bash
python3 secondary/hardware/tools/check_schematic.py
```
