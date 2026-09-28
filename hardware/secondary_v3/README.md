# Secondary board Rev N

Rev N replaces the Rev M design in `../secondary_v2`, which is kept for reference only. This folder holds the approved schematic and the routed PCB. The same PCB builds the secondary and the DAB primary.

Status on 24 September 2026:
- Schematic approved by Connor. ERC: 0 errors, 0 warnings.
- `tools/check_schematic.py`: PASS. It checks 296 specified pins, the intra-block chains, and that every symbol pin has a footprint pad.
- BOM: 96 fitted parts on 34 unique part numbers, plus 12 DNP tuning footprints. Rev M had 131 fitted parts.
- PCB: 100 × 100 mm, 4 layers, routed. DRC (kicad-cli 9.0.8, with schematic parity): 0 errors, 0 unconnected, 0 parity issues. The 10 remaining warnings are silkscreen clipped at the board edge by J2, J4, J5 and J6, which overhang the edge by design, and by the C102 outline, whose 16 mm can overhangs the left edge by about 0.2 mm.
- Fabrication package ready in `fab/`. Nothing has been ordered or uploaded.

## Files

| File | Contents |
|---|---|
| `secondary_v3.kicad_sch` | Root sheet: overview, sheet map, Rev N changes |
| `power_bus.kicad_sch` | J2 battery input, bulk capacitors, bleeder, V_BAT divider, F101/J6 fused output, mounting holes |
| `aux_supplies.kicad_sch` | 12 V (TRACO), 5 V (RECOM), 3.3 V LDO, J3 controller supply |
| `half_bridges.kicad_sch` | Legs A/B/C: UCC27282 + 2 × CSD19534KCS, local bus ceramics, DNP snubbers and clamps |
| `current_sensing.kicad_sch` | TMCS1133B2A on phase A, phase B and battery |
| `mode_relays.kicad_sch` | K701/K702, coil driver, J4 motor, J5 transformer |
| `hall.kicad_sch` | J7, Hall supply PTC, RC filters, SN74LV14A buffer |
| `controller_interface.kicad_sch` | J1 40-pin ribbon (team ICD, pin 37 now unconnected) |
| `IOBC_V3.kicad_sym`, `IOBC_V3.pretty` | Project symbols and the manufacturer land patterns KiCad lacks |
| `secondary_v3.kicad_pcb` | Routed 4-layer PCB, 100 × 100 mm |
| `secondary_v3.kicad_dru` | JLC via and silkscreen rules for the GUI (kicad-cli 9.0.8 does not apply this file; the authoritative limits are the net classes and Board Setup minimums in `secondary_v3.kicad_pro`) |
| `IOBC_V3.3dshapes/` | Simplified 3D models (VRML for the viewer, STEP for export) written by `tools/make_step_models.py` |
| `fab/` | JLCPCB upload zip (Gerber X2, Protel extensions; Excellon mm, separate PTH/NPTH, drill maps), layer PDF, 3D renders, board STEP |
| `tools/` | Generator (`build_schematic.py`, no longer run), connectivity checker (`check_schematic.py`), 3D model generator (`make_step_models.py`) |
| `launchpad_adapter.csv` | Ribbon-to-LaunchPad jumper map for the secondary |
| `launchpad_adapter_primary.csv` | Ribbon-to-LaunchPad jumper map for the DAB primary (second ribbon); see `docs/hardware/INTERNAL_ICD.md` |
| `bom/` | Purchasing BOM for both boards, harness, cables and magnetics (`IOBC_RevN_BOM_Mouser.xlsx`), with Mouser and LCSC upload CSVs and `mouser_first_cart.csv` (the 39 lines in the Mouser cart, checked on 27 September 2026: sections A–D without the jumper pack, plus the SB560 diode from G, with no spares except the board and pack fuses; $155.71 before tariff and shipping; the jumpers and the section H standoffs come from lab or own stock; marked in the spreadsheet's "First Mouser cart" column); rebuilt by `tools/build_bom.py` |

```bash
cd tools && python3 check_schematic.py
```

The schematic is approved and is now edited in KiCad only. Do not re-run `build_schematic.py`: it rewrites every sheet. `check_schematic.py` is the regression check; update its spec whenever the circuit changes.

Board checks and outputs (from this folder):

```bash
kicad-cli pcb drc --schematic-parity --severity-all secondary_v3.kicad_pcb
```

```bash
python3 tools/make_step_models.py
```

## Datasheet findings that changed the design

- **SN74LVC14A no longer claims Ioff.** TI deleted the partial-power-down feature from the datasheet. The Hall buffer is therefore the SN74LV14A, which does specify Ioff and has a 7 V input absolute maximum.
- **TMCS1133 unused pins.** When the comparator is unused, OC and ALERT go to GND and VOC goes to VS. Rev M had VOC dividers and an OC buffer; both are now removed.
- **The F28P65x LaunchPad's ADC defaults to an external 3.0 V reference (REF6230, J15 shunt fitted).** That is why the 150 Ω / 1 kΩ sensor attenuator stays: it puts +31 A at 2.87 V. V_BAT is scaled so 3.0 V corresponds to 53.7 V. The scaling also works with the internal 3.3 V range; only the firmware constants change.
- **UCC27282.** HB is supplied by the internal bootstrap diode. The inputs have 250 kΩ internal pull-downs. HO and LO tolerate −2 V for less than 100 ns, so the clamp diodes are DNP footprints only. The TI example sizes the bootstrap capacitor at about 100 nF for 52 nC gate charge, so 470 nF is ample for the CSD19534KCS (17 nC).
- **XT90/XT60/XT30 footprint polarity.** The KiCad footprints mark pad 1 as negative, and the schematic follows that. Check it against the Amass drawings before layout, together with the pin length of the F20 variants LCSC stocks for J4 and J5.
- **Battery range.** The 53.5 V / 1.3 A label came from a NIU 48 V charger given by mistake. The pack's charger is a Ji Yin JY-420150, 42 V / 1.5 A, for a 10S pack. All sizing uses 30–42 V.

## Layout rules adopted

JLCPCB 4-layer, JLC04161H-7628 stack-up (1.6 mm; 1 oz outer, 0.5 oz inner). These values come from JLC's capabilities page on 24 September 2026.
- Layers: L1 parts and routing; L2 solid GND with no routing; L3 DC_BUS pour under the legs plus routing; L4 routing with a GND fill.
- Net classes: Power (DC_BUS, BAT_IN, SW, PHASE, MOTOR, XFMR, BUS_OUT) and HighSide (HB, HO, GH, AUX_IN) have 0.5 mm clearance. Drive (LO, GL, rails) and Default have 0.2 mm.
- Minimums: track 0.15 mm, via 0.3 mm drill / 0.6 mm pad, annular ring 0.15 mm, copper to edge 0.5 mm, hole to hole 0.5 mm, hole clearance 0.25 mm. Through vias only; no blind vias; no via-in-pad; vias plugged (JLC multilayer default).
- Silkscreen: text at least 1.0 mm high with 0.15 mm stroke. Labels are kept at least 0.2 mm from any pad opening.
- Current: bus, battery and switch nodes run on pours with via fields. PHASE_A is a 3 mm L1 trace and PHASE_B is a 2.5 mm L4 trace plus an L1 pour. By IPC-2221 on 1 oz outer copper this is about a 10 °C rise at the 5 A demonstration current and about 40 °C at 10 A continuous. Order 2 oz outer copper if 10 A continuous is needed.
- Fab export: kicad-cli, Gerber X2 with Protel extensions and netlist attributes, soldermask subtracted from silk; Excellon in mm, decimal, absolute origin, alternate oval mode, separate PTH/NPTH files.

## Layout notes

- One PCB builds both boards. For the DAB primary, fit legs A/B only and wire relay pad 11 to pad 14 on the bare K701/K702 footprints. The primary also leaves off the current sensors U601–U603 (bridge pads 1 and 2 of each footprint with 18 AWG copper, because each sensor is in the power path), U202, U203, C203, C204 and J3. The full list is on the "Primary build" sheet of the BOM. The two pads of each relay terminal are joined on L3, so either 11 pad links to either 14 pad. Silk: "PRIMARY: LINK 11-14".
- High-side gate: each HO trace hops to L3 through two vias (at x = 13.2/39.2/65.2 mm) to cross the bootstrap-capacitor loop with 0.5 mm clearance. It no longer runs between the C_boot pads.
- Hall outputs to J1 pins 34–36 run on L3, then L4 along x = 66–68 mm, and reach the header from above and below the pin rows.
- Silkscreen: 14 test pads show their net name on silk, with the TP refdes on F.Fab. C204, C803 and R809 have no room for a legible label, so their refdes is on F.Fab only; use page 6 of `fab/secondary_v3_layers.pdf` as the assembly drawing. DNP parts carry a "DNP" label.
- 3D models: KiCad 9 has no models for the Amass XT90PW-M, XT60PW-F, XT30PW-F, MR30PW-FB or the G2RL-1-E relay. The Amass parts use box stand-ins from `tools/make_step_models.py`, with a red mark on the + pin (pad 2; pin 1 on the MR30). The relays use the G2RL-2 model (same body and pin grid). F801 uses the R_1812 model, J1 the 2 × 20 IDC header model, and the TSR a box stand-in.

## Open before ordering

1. **Amass pin length.** The LCSC parts for J4 (MR30PW-F20.G.Y) and J5 (XT30PW-F20.G.Y) have 2.0 mm tails. Through a 1.6 mm board that leaves about 0.4 mm protruding, too short for a reliable through-hole fillet on a 5–10 A joint. Either buy the 3 mm-tail variants, if Amass/LCSC stock them, or accept a top-side fillet and check it after soldering. Confirm the XT60PW-F (J6) tail length from the Amass drawing; it is not stated in the LCSC listing.
2. **Amass polarity.** The footprints and schematic use pad 1 = negative (chamfered housing corner). Check it against a physical part before soldering J2, J5 and J6.
3. Motor harness: the scooter's wiring is potted, so Connor will cut the leads and fit the board's mating connectors (3 phase wires to MR30, 5 Hall wires to JST XH: +5 V, A, B, C, GND; no temperature wire). Before first power, identify +5 V and GND on the Hall lead with a meter. The A/B/C order is calibrated in firmware against the phase order. J4 (MR30, about 15 A) is sized for the 5 A demonstration.
4. Team ICD: not reissued. The team board is already ordered; Rev N leaves ribbon pin 37 unconnected, and the host pull-up reads "no fault".
5. F201 uses 2 A to share a part number with F101. TRACO recommends 1.6 A slow-blow if a matching 1206 part is preferred.
6. **JLC order settings** (checked on the JLC quote page on 24 September 2026, parameters entered by hand, no upload; confirm at upload): 5 boards, FR-4 TG135, 4 layers, 100 × 100 mm, 1.6 mm, green/white, 0.5 oz inner, via covering "Plugged" (the default and free; JLC does not offer tented vias on multilayer boards), min via 0.3 mm, ±0.2 mm outline, 3–4 day build. Board price: $8.00 with 1 oz outer copper and leaded HASL; lead-free HASL $13.30; ENIG $25.70; 2 oz outer copper with leaded HASL $44.40. A 2–3 day build adds $66.20. Shipping to the US: UPS Saver $26.84, DHL $29.45 (2–4 business days), or Global Standard $8.96 (8–13 business days). JLC's factory is closed 25 and 27 September and 1–4 October. Upload `fab/secondary_v3_jlcpcb_gerbers.zip`.
