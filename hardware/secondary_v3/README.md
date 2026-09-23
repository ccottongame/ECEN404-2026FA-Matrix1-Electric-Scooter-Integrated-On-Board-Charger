# Secondary board Rev N (schematic draft)

Rev N replaces the Rev M design in `../secondary_v2`, which is kept for reference only. This folder holds the schematic only. There is no PCB yet.

Status on 23 September 2026:
- Draft schematic, not yet reviewed by Connor.
- ERC: 0 errors, 0 warnings.
- `tools/check_schematic.py`: PASS. It checks 296 specified pins, the intra-block chains, and that every symbol pin has a footprint pad.
- BOM: 96 fitted parts on 34 unique part numbers, plus 12 DNP tuning footprints. Rev M had 131 fitted parts.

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
| `tools/` | Generator (`build_schematic.py`) and connectivity checker (`check_schematic.py`) |
| `launchpad_adapter.csv` | Ribbon-to-LaunchPad wiring map for the secondary |
| `launchpad_adapter_primary.csv` | Ribbon-to-LaunchPad wiring map for the DAB primary (second ribbon on the same adapter); see `docs/hardware/INTERNAL_ICD.md` |
| `bom/` | Purchasing BOM for both boards, harness, adapter and magnetics (`IOBC_RevN_BOM_Mouser.xlsx`), with Mouser and LCSC upload CSVs; rebuilt by `tools/build_bom.py` |

```bash
cd tools && python3 build_schematic.py && python3 check_schematic.py
```

The generator rewrites every sheet. Once the schematic is reviewed and edited in KiCad, stop regenerating and keep `check_schematic.py` as the regression check, updating its spec whenever the circuit changes.

## Datasheet findings that changed the design

- **SN74LVC14A no longer claims Ioff.** TI deleted the partial-power-down feature from the datasheet. The Hall buffer is therefore the SN74LV14A, which does specify Ioff and has a 7 V input absolute maximum.
- **TMCS1133 unused pins.** When the comparator is unused, OC and ALERT go to GND and VOC goes to VS. Rev M had VOC dividers and an OC buffer; both are now removed.
- **The F28P65x LaunchPad's ADC defaults to an external 3.0 V reference (REF6230, J15 shunt fitted).** That is why the 150 Ω / 1 kΩ sensor attenuator stays: it puts +31 A at 2.87 V. V_BAT is scaled so 3.0 V corresponds to 53.7 V. The scaling also works with the internal 3.3 V range; only the firmware constants change.
- **UCC27282.** HB is supplied by the internal bootstrap diode. The inputs have 250 kΩ internal pull-downs. HO and LO tolerate −2 V for less than 100 ns, so the clamp diodes are DNP footprints only. The TI example sizes the bootstrap capacitor at about 100 nF for 52 nC gate charge, so 470 nF is ample for the CSD19534KCS (17 nC).
- **XT90/XT60/XT30 footprint polarity.** The KiCad footprints mark pad 1 as negative, and the schematic follows that. Check it against the Amass drawings before layout, together with the pin length of the F20 variants LCSC stocks for J4 and J5.
- **Battery range.** The 53.5 V / 1.3 A label came from a NIU 48 V charger given by mistake. The pack's charger is a Ji Yin JY-420150, 42 V / 1.5 A, for a 10S pack. All sizing uses 30–42 V.

## Open before layout

1. Motor harness: the scooter's wiring is potted, so Connor will cut the leads and fit the board's mating connectors (3 phase wires to MR30, 5 Hall wires to JST XH: +5 V, A, B, C, GND; no temperature wire). Before first power, identify +5 V and GND on the Hall lead with a meter. The A/B/C order is calibrated in firmware against the phase order. J4 (MR30, about 15 A) is sized for the 5 A demonstration.
2. Team ICD: not reissued. The team board is already ordered; Rev N leaves ribbon pin 37 unconnected, and the host pull-up reads "no fault".
3. F201 uses 2 A to share a part number with F101. TRACO recommends 1.6 A slow-blow if a matching 1206 part is preferred.
4. Plan the layout so the board fits 100 × 100 mm if possible, with holes near J2/J4/J5 and 0.5–0.6 mm outer-layer clearance on the bus and switch-node nets.
