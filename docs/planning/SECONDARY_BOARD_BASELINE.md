# Secondary board baseline — Rev N

Updated 24 September 2026. Rev N supersedes Rev M. The design lives in `hardware/secondary_v3/`; its README records status, checks and open items. Rev M (`hardware/secondary_v2/`) keeps only its schematic and routed 170 × 115 mm PCB, for reference; it will not be fabricated.

Status: schematic approved by Connor; ERC is clean and `tools/check_schematic.py` passes. The PCB is routed (100 × 100 mm, 4 layers). DRC with schematic parity is clean, and the JLCPCB upload package is in `hardware/secondary_v3/fab/` ($8.00 for 5 boards with leaded HASL and 1 oz outer copper, $44.40 with 2 oz, plus shipping). Open items before ordering (Amass pin length and polarity) are in the README. No purchase, fabrication, controller loading or powered test is authorized by this document.

## Purpose and use

- **Stage 1:** three-phase motor inverter with a LaunchPad over the 40-pin ribbon: Hall six-step drive, current limits, coast run/stop and mode transfer.
- **Stage 2:** bench SPS DAB test. A second copy of this board serves as the primary. On it, fit legs A/B and link relay pads 11 to 14 in place of K701/K702; leg C, J4, J6, J3 and the Hall section stay unfitted. The current sensors are also left off, with pads 1 and 2 of each footprint bridged because each sensor is in the power path, and so are the 5 V and 3.3 V regulators, which would then have no load. The primary runs from an isolated current-limited supply (the stand-in for the rectified mains), and its own supplies start at about 17 V. The transformer is 1:1 with about 20 µH series inductance: at 40 V in and 38 V out it has the same voltage ratio as the eventual 170 V system with a 4.5:1 transformer, and it can charge the pack. Wiring, pin assignments and bench set-ups are in the [internal ICD](../hardware/INTERNAL_ICD.md). One LaunchPad drives both boards, so their grounds are shared through the ribbons; the transformer does not isolate the two sides at the controller in this setup.
- **Stage 3 (stretch, and the backup if the team primary fails):** AC–DC front end, dedicated primary board, controlCARD carrier, enclosure.
- **Battery-only operation:** the board must run from the pack alone, with the controller powered from J3. The design must not depend on USB or a bench supply.
- Stay compatible with the team ICD so the team primary can be used if it works.

## Ratings and assumptions

| Item | Value |
|---|---|
| Battery | 10S Li-ion, 36 V nominal, 30–42 V. Charger: Ji Yin JY-420150, 42 V / 1.5 A. (The earlier 53.5 V / 1.3 A came from a NIU 48 V charger given by mistake.) The pack has a separate charge lead. Working assumption: the pack accepts charge current through the main (discharge) leads. The BMS overcharge cutoff may not cover that path, so firmware must end charging below full (for example 41 V, current tapering) instead of relying on the BMS. Verify with a current-limited bench test before relying on it. |
| Motor demonstration | Three-wire hub motor with Hall sensors, 20 kHz, at most 5 A instantaneous winding current, coast stop only. No commanded regeneration, no external wheel drive. |
| DAB | Legs A/B at 100 kHz, about 70 W target, at most 3 A RMS / 5 A peak bridge current. Pack charging current at most 1.5 A (charger rating) until the pack limits are known. |
| DAB magnetics estimate | 1:1 transformer plus about 20 µH total series inductance. At 40 V primary / 38 V secondary and 100 kHz this gives 70 W at 44° phase shift (2.6 A peak, 2.2 A RMS) and about 95 W maximum. See `simulation/dab`. |

## Selected implementation

| Function | Selection |
|---|---|
| Bridge | Three legs, each a UCC27282QDRQ1 (SOIC-8, automotive grade of UCC27282D) driving 2 × CSD19534KCS (TO-220, 100 V, Qg 17 nC). Gate drive: 10 Ω gate resistors, 10 kΩ gate-source and input pull-downs, 10 µF VDD, 470 nF bootstrap, 3 × 2.2 µF / 100 V 1210 bus ceramics under each FET pair. RC snubber and HO/LO Schottky clamps are DNP footprints. |
| Bulk and bleeder | 2 × Panasonic EEU-FS1J102 (1000 µF / 63 V): 2.0 mF nominal, 1.6 mF minimum. R101 10 kΩ 2512 bleeder: 42 V to 5 V in about 43 s. |
| Input and outputs | J2 XT90 male battery input (XT90PW-M). J6 XT60 female fused bus output (F101, 2 A SMD). An XT90-S anti-spark female and a 58 V-rated 10 A fuse go in the pack lead; there is no onboard precharge. |
| Auxiliary rails | F201 (2 A SMD), U201 TRACO TSR 1-48120WI to 12 V, U202 RECOM R-78E5.0-1.0 to 5 V, U203 AZ1117CH-3.3 to 3.3 V. J3 (JST XH) supplies the controller with 5 V. |
| Current sensing | TMCS1133B2A on phase A (U601), phase B (U602) and battery (U603). OC and ALERT tied to GND, VOC to VS (comparator unused). A 150 Ω / 1 kΩ attenuator gives `V = 1.4348 V + I × 0.043478 V/A`. Positive I_BAT = discharge. |
| Bus voltage | V_BAT = V_BUS / 17.9 (16.9 kΩ / 1 kΩ), 10 nF filter (τ ≈ 9.4 µs): 2.35 V at 42 V, 3.0 V at 53.7 V. |
| ADC reference | Scaling works with either reference. The firmware uses the internal 3.3 V reference on all three ADCs: with the external 3.0 V reference (REF6230, J15) selected, this LaunchPad read 0 on every channel. All signals stay below 3.0 V over their useful range. |
| Protection | All trips come from the C2000: CMPSS on the current and V_BAT signals and ePWM one-shot trip zones. There is no onboard comparator, latch or sensor OC path. The trips must stop both bridges, including the primary, within about 1 ms. |
| Mode relays | K701/K702 Omron G2RL-1-E-CF DC12. Common = sensed leg A/B, NC = motor A/B, NO = transformer (J5). One command, K_XFMR_CMD (ribbon pin 27), drives Q701 (FDN337N), with a 1N4148W flyback diode. Low or unplugged (R701 pull-down) = motor; high = charge. Leg C connects straight to motor phase C. |
| Hall interface | J7 (JST XH 5-pin: +5 V, A, B, C, GND), F801 0.2 A PTC. Per channel: 2.2 kΩ pull-up to 3.3 V, 1 kΩ / 4.7 nF filter, two SN74LV14A inverters (non-inverting overall; Ioff; 7 V input absolute maximum), 2.2 kΩ series resistor to the ribbon. |
| Connectors | Amass, bought from LCSC: XT90 male (J2), XT60 female (J6), MR30 3-pin (J4 motor), XT30 (J5 transformer), JST XH (J3, J7), Würth 2 × 20 keyed box header (J1). No two power ports can mate with each other. |
| Assembly | Hand-solder footprints (0805 minimum), SOIC/SOT-23/SOT-223/SOD, through-hole modules and power parts. |

Sizing notes (full detail on the sheets):
- Bulk ripple rating is about 4.7 A RMS against a 2.7 A worst-case screen.
- The bank meets the TI motor-drive screen of 1.5 mF effective.
- 1.6 mF absorbs 0.59 J between 42 V and 50 V.
- 12 V load is about 0.45 A worst case, below the 1 A module rating.
- Signals to the controller pass through series resistance, so an unpowered controller pin sees less than 2 mA; this keeps battery-only power-up safe.

## Ribbon interface (Rev N)

14 active signals, 16 grounds, 10 unused. No power on the ribbon.

| Ribbon | Function | Shared controlCARD | Standalone LaunchPad |
|---|---|---|---|
| 2 / 4 | PWM A upper / lower | GPIO4/60, HSEC50/125, ePWM3A/B | GPIO8/9, J4:40/39, ePWM5A/B |
| 6 / 8 | PWM B upper / lower | GPIO6/7, HSEC54/56, ePWM4A/B | GPIO10/11, J4:36/35, ePWM6A/B |
| 10 / 12 | PWM C upper / lower | GPIO12/13, HSEC58/60, ePWM7A/B | GPIO12/13, J2:13/J6:53 |
| 16 | V_BAT (bus / 17.9) | ADCC6, HSEC28 | ADCC6, J7:69 |
| 18 | I_BAT | ADCB4, HSEC24 | ADCA10, J7:67 |
| 20 / 22 | I_LEG_A / I_LEG_B | ADCB2/C2, HSEC18/31 | ADCA4/B7, J3:24/28 |
| 27 | K_XFMR_CMD: 0 motor, 1 charge | GPIO23, HSEC74 | GPIO23, J2:12 |
| 34 / 35 / 36 | HALL_A / B / C (push-pull through 2.2 kΩ) | GPIO20/21/22, HSEC68/70/72 | GPIO91/92/93, J6:55/54/J5:47 |
| 37 | Unconnected in Rev N (was SEC_FAULT_N). A host pull-up reads "no fault". | GPIO32, HSEC85 | no wire needed |

- Ground: 1–25 odd, 29, 33, 38.
- Unconnected: 14, 24, 26, 28, 30, 31, 32, 37, 39, 40. Do not repurpose 24 or 26.
- Host side, recommended for a host board: 33 Ω at each PWM source and pin 27; 330 pF to GND then 1.8 kΩ at each ADC input; no Hall pull-ups needed. Connor's LaunchPad set-up leaves these out and uses direct jumpers (see the internal ICD): PWM-synchronised sampling, a long enough acquisition window and CMPSS digital filters replace them, and the LaunchPad is powered from J3 so it is never off while a board is powered.
- The LaunchPad jumper maps for Rev N (ribbon to LaunchPad pins, no adapter board) are `hardware/secondary_v3/launchpad_adapter.csv` (secondary) and `launchpad_adapter_primary.csv` (DAB primary). The team ICD DOCX stays as issued: the team board leaves pin 37 unconnected.

## Open items

See `hardware/secondary_v3/README.md` for the full list. In short:
1. Motor and pack wiring are potted in the scooter. Connor will cut the leads and fit the board's connectors (motor: 3 phases to MR30, 5 Hall wires to JST XH; pack: XT90-S). Identify Hall +5 V and GND with a meter before first power; the A/B/C order is calibrated in firmware.
2. Team ICD: not reissued. The team board is already ordered; Rev N leaves ribbon pin 37 unconnected, and the host pull-up reads "no fault".
3. Verify XT90/XT60/XT30/MR30 pad polarity, and the pin length of the LCSC F20 variants (J4, J5), against the Amass drawings.
4. Lay out the board (target 100 × 100 mm, 0.5–0.6 mm outer-layer clearance on bus and switch-node nets, mounting holes near the power connectors).
