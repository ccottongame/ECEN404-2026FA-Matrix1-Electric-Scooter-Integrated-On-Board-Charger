# IOBC — integrated onboard battery charger

Fall 2026 capstone: a three-phase motor inverter for an electric scooter hub motor, whose power stage is reused as one bridge of a dual-active-bridge (DAB) battery charger. The target is a working proof of concept with useful measurements by early December 2026.

## Where things are

| Path | Contents |
|---|---|
| [docs/planning/SECONDARY_BOARD_BASELINE.md](docs/planning/SECONDARY_BOARD_BASELINE.md) | Current design baseline: scope, ratings, parts, ribbon pin map, open items |
| [docs/planning/CAPSTONE_EXECUTION_PLAN.md](docs/planning/CAPSTONE_EXECUTION_PLAN.md) | Schedule and demonstration plan |
| [hardware/secondary_v3](hardware/secondary_v3/README.md) | **Rev N board (active)**: KiCad schematic, generator and connectivity checker, LaunchPad adapter map |
| [hardware/secondary_v2](hardware/secondary_v2/README.md) | Rev M schematic and routed PCB, reference only |
| [firmware](firmware/README.md) | F28P65x CPU1 bring-up project (Makefile, driverlib) |
| [simulation/dab](simulation/dab/README.md) | Ideal SPS DAB PLECS model at the Stage 2 operating point |
| [validation/sps_stress.py](validation/sps_stress.py) | Analytical SPS power and current calculator |
| [docs/hardware](docs/hardware) | Team interface control document (ICD) |
| [docs/reference](docs/reference/README.md) | Reference library index (datasheets and app notes are kept locally, not in git) |

## Plan in one paragraph

**Stage 1:** the secondary board drives the hub motor from the 10S (30–42 V) pack using Hall six-step control, with an F28P65x LaunchPad over a 40-pin ribbon.

**Stage 2:** a second copy of the board acts as the primary bridge from an isolated bench supply. The two boards and a transformer form an SPS DAB, tested first into a resistive or electronic load, then briefly into the pack.

**Stage 3 (stretch, and the fallback if the team's primary board is not ready):** an AC–DC front end, a dedicated primary board and a controlCARD carrier.

For working conventions and tool paths, see [AGENTS.md](AGENTS.md).
