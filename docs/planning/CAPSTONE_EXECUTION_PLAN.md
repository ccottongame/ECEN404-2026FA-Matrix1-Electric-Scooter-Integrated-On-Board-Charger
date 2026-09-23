# Capstone execution plan

23 September to early December 2026, Rev N. Deliver a working motor inverter and an SPS DAB charging demonstration with measured results and a clear report. Design details are in the [baseline](SECONDARY_BOARD_BASELINE.md).

## Work sequence

| Step | Target dates | Deliverable | Done when |
|---|---|---|---|
| 1 Schematic review | by 26 Sep | Reviewed Rev N schematic | Connor's review comments resolved; ERC clean; `check_schematic.py` passes |
| 2 Layout and order | by 3 Oct | Four-layer PCB, 100 × 100 mm target, iron-friendly | DRC clean; schematic parity; bus/switch-node clearance 0.5–0.6 mm on outer layers; JLC quote; Gerbers ordered; parts ordered for two boards |
| 3 Firmware while boards ship | Oct, parallel | CPU1 project on a bare LaunchPad | PWM with deadband; CMPSS and trip zones proven with signal-generator inputs; ADC scaling; SCI logging |
| 4 Magnetics and loads | Oct, parallel | Transformer (1:1) and about 20 µH series inductance; load bank or lab electronic load | Turns ratio and inductance measured; load rated for about 100 W |
| 5 Board bring-up | mid to late Oct | Two assembled boards | Rails measured; gate waveforms at 20 V current-limited bus with the motor disconnected; trips stop the bridges |
| 6 Motor demo | late Oct to early Nov | Hall six-step drive, current-limited, coast stop, mode transfer | Hall table calibrated from back-EMF; current calibration; waveforms and temperatures recorded |
| 7 DAB demo | Nov | Second board as primary, isolated bench supply, SPS control | Power transfer into a resistive or electronic load; efficiency; trips; then a short supervised charge into the partly discharged pack |
| 8 Report and rehearsal | late Nov to early Dec | Repeatable demo and written report | Raw captures kept; model versus measurement compared; limitations stated |

Keep time for one board respin. These dates are planning targets, not supplier commitments.

## Equipment

- Isolated adjustable DC supply with current limiting, at least about 3 A at 40 V.
- Resistive load bank (3 × 50 Ω / 100 W on a heatsink) or a lab electronic load. Use CV mode to rehearse charging.
- Oscilloscope with a differential or isolated probe for the high-side gate and switch node; current probe; DMMs; a thermometer or thermal camera.
- The 10S pack, re-terminated with an XT90-S anti-spark connector and an inline fuse. The secured hub motor, re-terminated with MR30 and JST XH connectors.

## Limits

- **Motor:** coast-only, no commanded regeneration, at most 5 A.
- **DAB:** at most 3 A RMS / 5 A peak.
- **Pack charging:**
  - Short and supervised, starting from about 37–38 V.
  - Firmware stops well below full (about 40 V), because the pack's overcharge protection may not cover the main leads.
- All trips act in C2000 hardware independent of logging.
- Agree the concrete source, load, probe setup and limits before each powered test.
