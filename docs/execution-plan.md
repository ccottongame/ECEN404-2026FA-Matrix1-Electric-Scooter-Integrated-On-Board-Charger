# Capstone execution plan

23 September to early December 2026, Rev N. Deliver a working motor inverter and an SPS DAB charging demonstration with measured results and a clear report. Design details are in the [baseline](design-baseline.md).

## Work sequence

| Step | Target dates | Deliverable | Done when |
|---|---|---|---|
| 1 Schematic review | by 26 Sep | Reviewed Rev N schematic | **Done.** Review comments resolved; ERC clean; `check_schematic.py` passes |
| 2 Layout and order | by 3 Oct | Four-layer PCB, 100 × 100 mm target, iron-friendly | **Done.** DRC clean; schematic parity; bus/switch-node clearance 0.5–0.6 mm on outer layers; JLC quote; Gerbers ordered; parts ordered for two boards |
| 3 Firmware while boards ship | Oct, parallel | CPU1 project on a bare LaunchPad | **Done.** PWM with deadband; CMPSS and trip zones proven with signal-generator inputs; ADC scaling; SCI logging |
| 4 Magnetics, loads and adapter | Oct, parallel | 1:1 transformer (about 10 + 10 turns, ETD29) and a 20 µH gapped ETD29 inductor; lab DC electronic load (CV mode); LaunchPad adapter for both ribbons | Turns ratio and inductance measured; load rated for at least 150 W; adapter wired to the [interface control document](interface-control.md) and continuity-checked |
| 5 Board bring-up | mid to late Oct | Assembled secondary | **Done 1 Nov:** 101 of 101 bring-up checks pass ([bring-up](../validation/bringup.md)). The test primary's shortened bring-up is stage P of the verification plan |
| 6 Motor demo | early Nov | Hall six-step drive, current-limited, coast stop, mode transfer | **Motor drive and protection verified 5–9 Nov; mode-transfer checks in progress.** Hall table calibrated from back-EMF; current calibration; waveforms and temperatures recorded |
| 7 DAB demo | Nov | Second board as primary (supply A), SPS control from one LaunchPad | Dummy-load run: supply B through a diode plus the DC load in CV mode on the secondary, with supply B's current falling as DAB power rises; efficiency; trips on both boards. Then a short supervised charge into the partly discharged pack |
| 8 Report and rehearsal | late Nov to early Dec | Repeatable demo and written report | Raw captures kept; model versus measurement compared; limitations stated |

Steps 6 and 7 and battery-only power are verified by [`validation/verification-plan.md`](../validation/verification-plan.md) and its workbook (stages M, X, P, D, C, B; E2–E4 and the bench versions of V1–V8). The team-system tests are separate ([`validation/team-system-tests.md`](../validation/team-system-tests.md)); no step here depends on them.

Keep time for one board respin. These dates are planning targets, not supplier commitments.

## Equipment

- Supply A: isolated (floating), current-limited, at least 40 V / 3 A; two floating 30 V supplies in series are acceptable. Supply B: the E36311A (36 V / 1 A, ±25 V outputs in series), which only holds the secondary bus up before the DAB starts. The charging run needs only supply A.
- The lab DC electronic load in CV mode (about 38 V), standing in for the pack. The lab's resistors are 2 W at most, so there is no resistive load bank.
- Oscilloscope with a differential or isolated probe for the high-side gate and switch node; current probe; DMMs; a thermometer or thermal camera.
- The 10S pack, re-terminated with an XT90-S anti-spark female and an inline 10 A fuse rated 58 VDC. The secured hub motor, re-terminated with MR30 and JST XH connectors.

## Limits

- **Motor:** coast-only, no commanded regeneration, at most 5 A.
- **DAB:** at most 3 A RMS / 5 A peak.
- **Pack charging:**
  - Short and supervised, starting from about 37–38 V.
  - Firmware stops well below full (about 40 V), because the pack's overcharge protection may not cover the main leads.
- All trips act in C2000 hardware independent of logging.
- Agree the concrete source, load, probe setup and limits before each powered test.

## Stretch (soft, not scheduled)

Each item starts only once the verification plan stages it depends on have passed, and none of it is on the critical path.

- **Magnetics PCB:** a small board carrying the transformer and series inductor, with XT30 connectors, replacing flying leads.
- **LaunchPad harness PCB:** replaces the jumper wires. It carries both ribbon headers and the J3 5 V input, plus a scooter throttle input (Hall throttle about 0.8–4.2 V, divided into an ADC pin) and an I²C display output for status. With the throttle, V3 can run from a throttle instead of the console.
- **AC–DC front end:** turns 120 V AC into about 36–40 V DC for the test primary, using a line-frequency isolation transformer, bridge rectifier, bulk capacitance, fuse and inrush limit. Wall power then runs through the test primary into the DAB.
