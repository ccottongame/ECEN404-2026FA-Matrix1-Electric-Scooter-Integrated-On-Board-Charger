# Rev N secondary: verification after bring-up

Bring-up finished on 1 November 2026: 101 of 101 rows pass ([`bringup.md`](bringup.md), [`results/bringup_results.xlsx`](results/bringup_results.xlsx)). This plan covers everything else on the secondary side:
- motor drive;
- the DAB bench with the test primary;
- charging;
- battery-only power.

Results go in [`results/secondary_verification.xlsx`](results/secondary_verification.xlsx), with one sheet per stage. Each row's **Covers** cell names the Status Update 5 test (E2–E4, V1–V8) that it counts towards, and the **Summary** sheet adds those rows up. E1 is the bring-up workbook.

System tests with the team primary are not part of this plan, and nothing here depends on them.

**Rules that apply to every stage:**
- Agree the set-up (source, load, probes, limits) before powering. The **Set-ups** sheet lists them.
- Go in order and stop at the first FAIL.
- Keep raw captures: console logs go in `secondary/validation/logs/` (`secondary/firmware/tools/console.py --note …`), and scope photos in `secondary/validation/scope/<stage>/`, named by row.
- Tape over the six MOSFET tabs before probing. Probe SW at the J4 pins, or at the J5 pads in DAB mode, not beside the MOSFETs.
- Probe grounds go on board GND only.

## Order and dependencies

| Stage | Sheet | Needs | Target week |
|---|---|---|---|
| M: motor | M Motor | Motor and pack leads re-terminated; F1 for M5 | 2 Nov |
| X: magnetics and bench | X Magnetics+bench | Cores and bobbins (Mouser, 26 Oct), magnet wire, LCR meter | 2 Nov, in parallel with M |
| P: test primary | P Test primary | Second board assembled to the primary build; F1 for P5.8 | 9 Nov |
| B: battery-only | B Battery-only | M6 passed | 9 Nov |
| D: DAB bench | D DAB bench | X and P passed, DC load, supply A ≥ 3 A | 9–16 Nov |
| C: charging | C Charging | D passed; F2 for C2 | 16 Nov |

## Firmware needed first

| ID | Change | Used by | Status |
|---|---|---|---|
| F1 | `set trip <ileg\|ibat\|vsec\|vpri> <value>` changes a CMPSS trip level at run time. It works only while idle, can only lower a level (never above the `board.h` default), and reset restores the defaults. Typing `set trip` alone prints the current levels. | M5, P5.8, D4 | Done |
| F2 | `set chgstop <V>` changes the charge stop at run time, up to 41 V. Reset restores 40 V. | C2 | To do |
| F3 | Copy the `cal` output (`HALL_ALIGN`, `SIGN_IA`, `SIGN_IB`) into `board.h`, rebuild and commit. | M3.5 | Done (5 Nov) |

The accidental tab shorts on 1 November tripped the leg-current protection and stopped the bridge. The low-voltage faults seen with them were probably the undervoltage check firing as the bus collapsed. These show the trip paths work, but they are not timed or repeatable evidence. M5 and D4 provide that.

## Stage M: motor

**Set-up:**
- E36311A with its ±25 V outputs in series and tracking on.
- 36 V, 300 mA limit for M1, then 1 A.
- Motor on J4 (MR30) and Hall lead on J7.
- LaunchPad on USB, as in bring-up step 5.
- Wheel lifted and secured.
- Current probe on the phase A wire, and a DC clamp meter.

The supply's 1 A limit is the safety net. If the supply goes into current limit (CC) during acceleration, the bus sags towards the 28 V undervoltage limit. When that happens, step the command more gently rather than raising the limit.

**M0 Leads.** The motor and pack wiring is potted in the scooter.
1. Cut the phase wires and fit them to the MR30. Record the colour order; any order works, because `cal` sorts it out.
2. Find the Hall +5 V and GND wires with the meter **before** connecting anything.
3. Fit the XT90-S and the 10 A / 58 V fuse to the pack lead.

**M1 Halls by hand.** With `t` on and the bridges off, turn the wheel slowly. The H field must step through six distinct codes, never 0 or 7, with one bit changing per step. Scope J1 pins 34–36 for clean edges.

**M2 Open loop.**
1. `ol 0.02 2`, then raise `m` by 0.01 until the wheel turns.
2. Then try `ol <m> 10`.
3. `s` and a space on an empty line must both stop it, and the wheel then coasts.

**M3 Hall calibration.**
1. Run `cal`. It holds each phase pair at 2 A. During the A+ step, the DC clamp on the phase A wire gives a second reading of the I_LEG_A gain (M3.4).
2. Copy the printed table into `board.h` (F3), then `make load-flash`, commit, and run `cal` again to confirm it gives the same table.

**M4 Closed loop.**
1. `run 0.5`, then `s`, then `run -0.5`, then `run 1`. Log each run on the **Motor runs** sheet.
   Peak current (M4.4, M6.5): type `ipk` to clear it, start the run, then `ipk` again. It reports the largest |IA|, |IB| and |IC| (IC = −(IA + IB)) over every 20 kHz sample since it was last asked. Scoping J1 pins 20 and 22 is an optional cross-check.
2. Scope the SW overshoot at the J4 pins under motor current. This is the loaded part of E2: the lab has no power resistors, so the motor is the load.
3. Stall check: hold the wheel by hand at `run 0.5`. The firmware faults "stall" after about 3 s.

**M5 Trips (F1).**

| Check | Command | Measure |
|---|---|---|
| Leg overcurrent | `set trip ileg 2`, then `run 3` | CH1 on J1 pin 20 (I_LEG_A, 1.52 V at 2 A), CH2 on J1 pin 2 (PWM_AH). Trigger on CH1 rising through 1.52 V. Time from the crossing to PWM low must be < 1 ms. |
| Undervoltage | `run 0.5`, lower the bus from 36 V | Fault at 28 V |
| Overvoltage | `set trip vsec 38`, `ol 0 0`, raise the bus from 36 V | Trip at 38 V |

Power-cycle and confirm the levels are back to 8 A and 45 V.

**M6 Pack.**
- The pack should be at storage charge (36–38 V), not just off the charger.
- Plug in through the XT90-S.
- Check the rails, and that the firmware V reading is within 0.5 V of the meter.
- `run 1`, `2`, `3`, then `run 5` from standstill: peak ≤ 5 A (`ipk`).
- Compare IBAT with the clamp on the pack lead.
- After 5 minutes at `run 3`, record temperatures on the **Thermal** sheet.

**M7 Mode transfer.** Each of these must be refused:
- `mode d` while running;
- `mode d` straight after `s` while the wheel coasts;
- `run`, `cal` or `ol` in DAB mode.

`mode d` is accepted once the wheel has been still for 0.5 s. Scope J1 pin 27 against J1 pin 2: the relay edge comes at least 100 ms after the last PWM edge.

## Stage X: magnetics and bench

Wind the 1:1 transformer (about 10 + 10 turns, ETD29) and the gapped inductor, then measure at 100 kHz with the LCR meter:
- turns ratio, using a signal generator and the scope (1.00 ±5 %);
- magnetizing inductance, at least 300 µH (this keeps the magnetizing current ≤ 0.35 A peak at 40 V);
- leakage inductance;
- DC resistance;
- insulation between windings.

**Adjust the inductor gap until inductor plus leakage is 20 µH ±10 % (X2.4).** That measured value drives the model on the **DAB sweep** sheet.

**Bench equipment:**
- **Supply A:** at least 40 V and 3 A, floating. Two floating 30 V supplies in series will do.
- **Supply B:** the E36311A at 36 V / 1 A.
- **DC electronic load:** CV mode, at least 150 W.
- **SB560:** anode to supply B, cathode to the secondary bus.
- 14 AWG banana–XT90 leads.
- XT30 plugs on the magnetics leads, and the transformer dot marked.

## Stage P: test primary

This is the second Rev N board in the primary build: legs A and B only, relay pads 11–14 linked, current-sensor pads 1–2 bridged, and no 5 V or 3.3 V regulators. The full list is the "Primary build" BOM sheet and the [interface control document](../docs/interface-control.md).

It's a shortened version of bring-up:
- **P0–P1 Unpowered:** visual and resistance checks, including the links and bridges (J2 pad 2 to DC_BUS, SW_A to J5 pad 1, SW_B to J5 pad 2, all about 0 Ω).
- **P2 First power:** 12 V module start-up and rails.
- **P3 Static gates:** the board has no +3V3, so use two AA cells (− to GND) as the 3 V logic source.
- **P4 LaunchPad:** the primary jumpers per `launchpad_adapter_primary.csv`, and the VP reading against the meter.

**P5 Switching:**
- J5 empty on both boards.
- Secondary at 36 V from the E36311A; primary from supply A at 30 V / 200 mA.
- `mode d`, then `dab 0`. Check 100 kHz, the B leg inverted relative to A, and the dead time.
- `dab 20`: the secondary SW_A lags the primary SW_A by 0.556 µs.
- Lower supply A until the primary is held off (fault at 18 V). This is the loss-of-supply behaviour in V7.
- With F1, `set trip vpri 32` and raise supply A to check the primary overvoltage trip.

## Stage D: DAB bench (set-up A with the DC load)

```
supply A (floating, 36 → 40 V, 0.5 → 3 A) ──► primary J2
E36311A 36 V / 1 A ──►|── SB560 ──┬──► secondary J2
                                   └── DC load, CV 38 V
primary J5 ── inductor ── transformer 1:1 ── secondary J5
```

Supply B (the E36311A) keeps the secondary alive at about 35.6 V. As the DAB delivers power, the bus rises to 38 V, where the CV load absorbs it, and supply B's current falls to zero. The load therefore stands in for the pack. The lab has no power resistors, which is why it's used.

**D1 First transfer** (supply A 36 V / 0.5 A):
1. `mode d`, then `dab 5`.
2. Load current should rise, supply B's current fall, and IBAT go negative.
3. If the power goes the wrong way: `s`, `set pol -1`, and repeat.
4. Check the transformer current with the current probe on a J5 lead: a trapezoid with no DC offset.

**D2 Sweep** at Vp 40 V and Vs 38 V, through 5, 10, 20, 30 and 44°. Log every point on the **DAB sweep** sheet:
- P_DAB = Vs × (I_load − I_supplyB).
- The model uses the measured L.
- **E4 passes at 44° if P_DAB ≥ 63 W and is within 10 % of the model.**
- At 44°, also check the current peak (≤ 5 A), RMS (≤ 3 A), SW overshoot (< 80 V), and that the inductor current stays linear.

**D3 Heat:** 10 minutes at 44°, then the **Thermal** sheet.

**D4 Faults (F1):**

| Fault | How | Expected |
|---|---|---|
| Leg overcurrent | `set trip ileg 1.5`, `dab 30` | Both boards' SW stop. Time from the J1 pin 20 crossing to primary PWM_AH (J8:78) low < 1 ms. |
| Battery current | `set trip ibat 1`, `dab 30` | Trip on I_BAT |
| Loss of supply A | Turn supply A off at `dab 20` | Fault, both bridges stop, supply B holds the bus |
| Reverse flow / overvoltage | `set trip vsec 39`, `dab 20`, raise the load's CV setpoint to 40 V | Bus trips at 39 V |

After each fault, `clr` and run again.

## Stage C: charging (set-up B)

```
supply A (40 V / 3 A) ──► primary J2
pack (XT90-S + 10 A fuse) ──► secondary J2      no supply B, no load
```

**C0 Before charging:**
- The pack must be at 36–38.5 V.
- The baseline assumes the pack takes charge through its main leads, so check that first. Set the E36311A to the pack voltage + 0.6 V, with a 200 mA limit, through the SB560 so the pack can't push current back into the supply. Current must flow into the pack.
- Record anything the BMS does.

**C1 Current:**
- `chg 0.5`: IBAT ≈ −0.5 A. Check it against the clamp on the pack lead.
- Then `chg 1.5`.
- The current must never exceed 1.5 A across the whole log.
- After 10 minutes at 1.5 A, record temperatures on the **Thermal** sheet.

**C2 Stop (F2):**
1. `set chgstop` to the pack voltage + 0.5 V, so the stop comes within minutes.
2. `chg 1.0`.
3. The current tapers, then "charge done" prints within 0.2 V of the set value.

After a reset the stop is back at 40 V. Raise `CHG_STOP_V` to 41 V in `board.h` after these runs, as the firmware plan says. Turning supply A off mid-charge must give a fault with both bridges stopped.

## Stage B: battery-only

1. Set the LaunchPad to external 5 V (SPRUJ71 Table 3-2): **remove both JP1 shunts, fit J16, and keep J15 out.**
2. Meter the J3 cable's polarity at LaunchPad J3:21/22.
3. With USB unplugged, plug in the pack. The LaunchPad power LED comes on, and 5 V and 3.3 V are in range.
4. Plug USB in after at least 10 s. The console should answer with no boot banner, which shows it booted from flash on pack power.
5. Check that the USB-C shield is isolated from board GND (> 1 MΩ).
6. Run the motor from pack power.
7. Record the idle drain, and power-cycle five times.

From here on, use this LaunchPad configuration for every pack run. USB is then only for the console.

## Pass limits introduced here

These are working limits, not part ratings. Change them on the sheets if a datasheet or the course sets tighter ones.

| Quantity | Limit | Reason |
|---|---|---|
| Switch-node overshoot | < 80 V at 36–40 V | Status Update 5 (100 V MOSFETs) |
| Sensor gain against the clamp | ±10 % | Enough for 5 A and 1.5 A limits with 8 A trips |
| Total series L | 20 µH ±10 % | The model and the 70 W point |
| Model match | ±10 % at the 70 W point | Status Update 5 |
| Temperatures | Semiconductors 80 °C, bulk caps and relays 70 °C, connectors 60 °C, magnetics 100 °C, pack 45 °C | Margin below ratings for open-air bench runs |
