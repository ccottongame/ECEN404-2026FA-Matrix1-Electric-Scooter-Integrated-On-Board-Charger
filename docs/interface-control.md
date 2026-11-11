# Interface control: Rev N boards, LaunchPad and bench set-ups

How two Rev N boards (secondary and DAB primary) connect to one F28P65x LaunchPad and to the bench. The ribbon pinout at the board is the team ICD's; the team board leaves ribbon pin 37 unconnected, and nothing here changes the pinout.

Sources: the Rev N schematic in [`hardware/secondary`](../hardware/secondary/README.md), the LaunchPad board file in C2000Ware (`boards/.meta/LAUNCHXL_F28P65X.syscfg.json`), the LaunchPad schematic (SPRR480) and user guide (SPRUJ71), and the F28P65x datasheet pin attributes. The secondary jumper map was wired and checked in bring-up step 5; the primary map is checked in verification stage P.

## 1. Board connectors

Both boards use the same PCB. Pad 1 is negative on every Amass connector.

| Connector | Function | Part | Pins | Secondary | Primary |
|---|---|---|---|---|---|
| J1 | Ribbon to the LaunchPad (jumpered) | 2 × 20 keyed box header | Rev N ribbon map | Fitted | Fitted |
| J2 | Main power input (DC bus) | Amass XT90 male | 1 −, 2 + | Pack, or supply B | Supply A |
| J3 | 5 V out to the LaunchPad | JST XH 2-pin | 1 +5 V, 2 GND | XH cable to LaunchPad J3:21/J3:22 | Not fitted |
| J4 | Motor phases | Amass MR30 female | 1 A, 2 B, 3 C | Motor | Not fitted |
| J5 | Transformer (DAB) | Amass XT30 female | 1 XFMR_A, 2 XFMR_B | Transformer secondary | Inductor + transformer primary |
| J6 | Fused bus out (2 A) | Amass XT60 female | 1 −, 2 + | Spare output | Not fitted |
| J7 | Hall sensors | JST XH 5-pin | 1 +5 V, 2 A, 3 B, 4 C, 5 GND | Motor Hall lead | Not fitted |

Primary build differences: no leg C, no Hall section, no F101/J6/J4/J3, and the relays are replaced by wire links from pad 11 to pad 14 on the K701 and K702 footprints, so legs A and B connect permanently to J5. The current sensors U601–U603 are not fitted: pads 1 and 2 of each footprint are bridged with 18 AWG copper, because each sensor is in the power path. With no sensors and no Hall section, the 5 V and 3.3 V rails have no load, so U202, U203, C203 and C204 are left off too. In charge mode the secondary's U601/U602 carry the same transformer current and trip both bridges; the bench supply shows the primary input current. The full list is on the "Primary build" sheet of `hardware/secondary/bom/IOBC_RevN_BOM_Mouser.xlsx`.

## 2. LaunchPad connection

There is no adapter board. Each board's ribbon (socket–socket IDC) ends in a free socket. Male–female jumpers run from that socket to the LaunchPad's male BoosterPack pins (J1–J8):

- **Secondary:** 14 signals plus 2 grounds (ribbon pin 21 to J6:60, pin 23 to J7:62), mapped by [`launchpad_adapter.csv`](../hardware/secondary/launchpad_adapter.csv).
- **Primary:** 5 signals (PWM A/B and V_BAT) plus 1 ground (ribbon pin 3 to J2:20), mapped by [`launchpad_adapter_primary.csv`](../hardware/secondary/launchpad_adapter_primary.csv).
- **5 V:** two JST XH pre-crimped leads with an XHP-2 housing on each end, from the secondary J3 to LaunchPad J3:21 (+5 V) and J3:22 (GND). XH contacts fit the LaunchPad's 0.64 mm square pins. The LaunchPad end has no key: mark pin 1 (+5 V) on both housings and check polarity with a meter before first power.
- No conditioning at the LaunchPad end. The current-sense outputs drive the cable through about 130 Ω, and V_BAT has 10 nF at its source. If a PWM edge rings, add 33 Ω in series with that jumper.
- Only 4 LaunchPad ground pins are on the BoosterPack headers (J2:20, J3:22, J6:60, J7:62), and the 5 V cable uses J3:22. Route each ground jumper alongside that board's PWM jumpers and keep the bundle short.
- Power-up order: without the adapter's 1.8 kΩ series resistors, a powered board can push current into an unpowered LaunchPad's ADC pins. Power the LaunchPad from the secondary J3 as below, so both come up together, and never leave the primary powered with the LaunchPad off.

### LaunchPad power

External 5 V configuration (SPRUJ71 Table 3-2): **remove both JP1 shunts, fit J16.** The MCU side then runs from the secondary J3, and the USB-C/XDS110 side stays galvanically isolated from the power-stage ground, so the laptop is not tied to either bench supply. Never power the LaunchPad from both USB (JP1 fitted) and J3.

### Signal assignment

| Signal | Secondary: LaunchPad pin | Secondary: peripheral | Primary: LaunchPad pin | Primary: peripheral |
|---|---|---|---|---|
| PWM_AH / PWM_AL | GPIO8 / GPIO9 (J4:40 / J4:39) | ePWM5A/B | GPIO0 / GPIO1 (J8:78 / J8:77) | ePWM1A/B |
| PWM_BH / PWM_BL | GPIO10 / GPIO11 (J4:36 / J4:35) | ePWM6A/B | GPIO2 / GPIO3 (J8:80 / J8:79) | ePWM2A/B |
| PWM_CH / PWM_CL | GPIO12 / GPIO13 (J2:13 / J6:53) | ePWM7A/B | not connected | – |
| V_BAT | ADCINC6 (J7:69) | CMPSS10 HP1/LP1 | ADCINA14/B14/C14 (J3:23) | CMPSS4 HP0/LP0 |
| I_BAT | ADCINA10 (J7:67) | CMPSS8 HP1/LP1 | not connected (U603 not fitted) | – |
| I_LEG_A | ADCINA4 (J3:24) | CMPSS2 HP0/LP0 | not connected (U601 not fitted) | – |
| I_LEG_B | ADCINB7 (J3:28) | CMPSS7 HP2/LP2 | not connected (U602 not fitted) | – |
| K_XFMR_CMD | GPIO23 (J2:12) | GPIO | not connected | – |
| HALL_A/B/C | GPIO91/92/93 (J6:55 / J6:54 / J5:47) | GPIO / eCAP | not connected | – |

No LaunchPad pin is shared between the two ribbons. Each CMPSS module is used by one signal only, and every secondary current channel has both a high and a low comparator, so both current directions can trip. Leave CMPSS5, CMPSS6 and CMPSS11 disabled: their primary inputs are not connected.

### Scaling (both boards)

- Current (secondary only): `V = 1.4348 V + I × 0.043478 V/A` (±31 A span). I_BAT is positive for pack discharge, negative for charging.
- Voltage: `V_BAT = V_BUS / 17.9`. The divider is passive, so the primary V_BAT reading is valid even before the primary's own supplies start.
- ADC reference: internal 3.3 V, set by the firmware on all three ADCs. With the external reference selected, this LaunchPad read 0 on every channel (1 October 2026), so J15 is not relied on.

## 3. Firmware rules that follow from the wiring

- ePWM1 is the master time base. ePWM2 (primary leg B) and ePWM5/6 (secondary legs A/B) synchronise to it; the SPS phase shift is the ePWM5/6 phase offset. ePWM7 (secondary leg C) is used only in motor mode.
- Every CMPSS trip, from either board, goes through the ePWM X-BAR to one-shot trip zones on ePWM1, 2, 5, 6 and 7: any fault stops both bridges.
- The primary's supplies start at about 17 V on its input. Keep the primary PWM disabled until its V_BAT reads about 20 V, and disable it again if V_BAT falls below that.
- K_XFMR_CMD: stop both bridges and the motor before changing it.

## 4. Bench set-ups

Both bench supplies must be isolated (floating): the two boards share ground through the LaunchPad.

**A. Dummy-load run (no pack)**. The lab has no power resistors, so the load is the DC electronic load in CV mode.
```
supply A (isolated, "rectified mains", ≥ 3 A) ──► primary J2
supply B (E36311A, 36 V / 1 A) ──►|── SB560 ──┬──► secondary J2
                                                └── DC load, CV 38 V
secondary J3 ──► LaunchPad J3:21/22
primary J5 ── inductor (~20 µH) ── transformer 1:1 ── secondary J5
```
Supply B holds the secondary bus like a battery, so the secondary electronics and relays are alive before the DAB starts. As the DAB delivers power the bus rises to the load's CV setpoint (38 V), where the load absorbs it; supply B's current falls to zero as DAB power rises. The diode stops the DAB pushing current back into supply B; the secondary V_BAT overvoltage trip covers the case where the load stops absorbing (verification D4.5).

**B. Charging run**
```
supply A ──► primary J2
pack (XT90-S anti-spark + 10 A 58 V fuse) ──► secondary J2
secondary J3 ──► LaunchPad J3:21/22
```
Short and supervised, from about 37–38 V; firmware stops at about 40 V.

**C. Motor mode**
```
pack ──► secondary J2;  motor ──► J4 and J7;  secondary J3 ──► LaunchPad J3:21/22
```
The primary ribbon and board are not needed.
