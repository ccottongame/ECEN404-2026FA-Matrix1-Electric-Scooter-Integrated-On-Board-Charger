# Rev N secondary board: post-soldering bring-up

This is for the fully soldered secondary board, before the magnetics or any of the J2/J4/J5/J6 connectors are fitted.

**Equipment:**
- Keysight E36311A supply
- Multimeter (DMM)
- Banana-to-breadboard-pin leads (the lab's own, so nothing gets soldered to them)
- Oscilloscope
- 22 AWG wire

**How it runs:** go in order and stop at the first failure. Each powered step starts at a low voltage and a tight current limit, so a fault shows up as the supply going into current limit (CC), not as smoke.

**Before any powered step,** agree the set-up with whoever runs the lab bench.

---

## Reference

### Supply set-up (E36311A)

No single output reaches 36 V. Use the **+25 V and −25 V outputs in series:**

| Board | E36311A |
|---|---|
| + (J2 pad 2, BAT_IN) | **+25 V** output, + terminal |
| − (J2 pad 1, GND) | **−25 V** output, − terminal |
| — | **COM: leave it unconnected.** Leave the chassis/earth terminal unconnected too. |

- **Turn tracking on,** so the two outputs move together.
- **Bus voltage = 2 × the voltage set on each output.**
- **Set the same current limit on both outputs.** Both carry the full current, and the lower setting wins.
- **Maximum is 1 A.** That's enough for all of bring-up, but not for the DAB or a loaded motor.
- **Leave the 6 V / 5 A output off.**

| Step | Set on each output (tracking) | Bus | Limit on both |
|---|---|---|---|
| 2a: first power | 0 → 7.5 V | 0 → 15 V | 50 mA |
| 2b: 12 V start | 7.5 → 10 V | 15 → 20 V | 100 mA |
| 2c: rail checks, sweep | 15 → 21 V | 30 → 42 V | 100 mA |
| 3: relays | 18 V | 36 V | 150 mA |
| 4: static gate tests | 10 V | 20 V | 100 mA |
| 5: LaunchPad | 15 → 21 V | 30 → 42 V | 150 mA |
| 6: PWM, no load | 10 V, then 18 V | 20 V, then 36 V | 100 mA |

**Never go above 42 V.** Firmware trips at 44/45 V, and C101/C102 are rated 63 V.

### Connecting to the board

**Power leads (J2):** J2's XT90 footprint has two large holes, one per pad.
1. Solder about 20 cm of 22 AWG into each:
   - **red into pad 2 (+)**
   - **black into pad 1 (−)**
2. Fill each hole with solder, then tape the wires to the board edge for strain relief.

**22 AWG to the breadboard-pin leads,** without soldering the leads:
- **Best: a small solderless breadboard as a junction.**
  - Plug the red lead's pin and the red 22 AWG end into the same row.
  - Do the same for black, at least 5 rows away.
  - This needs solid-core wire. If yours is stranded, tin the last 8 mm of the 22 AWG (your wire, not the lab's lead) so it pushes in cleanly.
- **If you don't have a breadboard:**
  1. Strip 15 mm of the 22 AWG.
  2. Wrap it tightly, 6 or more turns, around the lead's metal pin.
  3. Cover the joint with electrical tape.
  - Fine at these currents (150 mA or less).
- **Tug-test both joints, and keep them taped apart.** If they touch at 40 V, that's a direct short.
- **Breadboard contacts and the thin leads are good for about 0.5 A.** All of this procedure stays under 0.2 A.

**Test pads:** solder a small loop (a cut resistor lead) onto each of these, so probes and mini-grabbers can hook on:

| Pad | Net | x, y (mm) |
|---|---|---|
| TP101 | DC_BUS | 70, 97 |
| TP102 | GND | 74, 97 |
| TP201 | +12 V | 55, 92 |
| TP202 | +5 V | 78, 13 |
| TP203 | +3.3 V | 93, 20 |
| TP301 / TP302 / TP303 | GH_A / GL_A / SW_A | 6,25 / 24,26 / 17,37 |
| TP401–TP403, TP501–TP503 | The same for legs B and C | See the silk |

Positions are measured from the top-left corner, with the J1 header along the top edge.

**J1 (40-pin header):**
- Probe the header pins directly.
- **Every odd pin from 1 to 13, and pins 15–25, 29 and 33, is GND.** Pin 21 is a handy ground reference.
- Signals:

| Pins | Signals |
|---|---|
| 2 / 4 | PWM_AH / AL |
| 6 / 8 | PWM_BH / BL |
| 10 / 12 | PWM_CH / CL |
| 16 | V_BAT |
| 18 | I_BAT |
| 20 | I_LEG_A |
| 22 | I_LEG_B |
| 27 | K_XFMR_CMD |
| 34 / 35 / 36 | HALL_A / B / C |

**Other connectors:**

| Connector | Pins |
|---|---|
| J3 | Pin 1 = +5 V out (for powering the LaunchPad later) |
| J4 | Pads 1/2/3 = motor A/B/C |
| J5 | Pads 1/2 = XFMR_A/B |
| J6 | Pad 2 = BUS_OUT (through F101) |
| J7 | 1 = +5 V (through F801), 2/3/4 = Hall A/B/C, 5 = GND |

### Scope rules

- The supply floats, so **the scope ground clip makes board GND earth.** That's fine.
- **Clip every probe ground to board GND only** (TP102, a J1 odd pin, or Q302 pin 3).
- **Never clip a ground to SW_x, GH_x or DC_BUS.** That shorts through the scope's earth.
- To see high-side gate drive, measure GH and SW on two channels and use the math function **CH(GH) − CH(SW)**.

---

## Step 0: Visual inspection (unpowered)

Use magnification.

1. **Polarity:**
   - C101 and C102: the stripe goes on the shaded half of the silk.
   - D701: the band matches the silk.
   - Pin 1 on U301, U401, U501, U801, U601–U603 and U203.
   - Q301–Q502: the tab is on the double-line side.
2. **Bridges:**
   - Every SOIC/TSSOP pin row, especially U301/U401/U501, U801 and U601–U603.
   - 0805s next to the drivers.
3. **The three parts with no silk label:** C204 (95,20), C803 (95,38) and R809 (96,33) must be fitted.
4. **Easily swapped pairs:**
   - R802 / R803
   - R803 / R805 (stacked labels)
   - R804 / C802
   - R801 / C801

   Check each part's value against the Placement tab of the BOM spreadsheet.
5. **Flux:** clean it all off. Residue can leak on the 1 kΩ / 16.9 kΩ V_BAT divider and the gate pull-downs.
6. **Leave the ribbon and the LaunchPad disconnected** until step 5. With J1 empty:
   - The board's 10 kΩ pull-downs hold all six MOSFETs off.
   - K_XFMR_CMD is held low, so the relays rest in motor position.

## Step 1: Resistance and continuity (unpowered)

Meter in Ω mode. **Black lead on TP102 (GND)** unless the table says otherwise. Capacitor-loaded nets climb for a few seconds, so wait for the reading to settle.

| # | Measure | Expect | A fault looks like |
|---|---|---|---|
| 1.1 | TP101 (DC_BUS) to GND | Settles at about 6.4 kΩ (10 kΩ bleeder in parallel with the 17.9 kΩ divider) | Under 1 kΩ: a short or wrong part |
| 1.2 | J2 pad 2 to TP101 | About 0 Ω (U603 current path) | Open: U603 power-pin joint |
| 1.3 | J2 pad 1 to TP102 | About 0 Ω | Open |
| 1.4 | TP101 to J6 pad 2 | About 0 Ω (F101) | Open: F101 missing or bad joint |
| 1.5 | TP101 to U201 pin 1 (AUX_IN) | About 0 Ω (F201) | Open: no 12 V later |
| 1.6 | TP201 (+12 V) to GND | Climbs, well above 100 Ω | Near 0 Ω |
| 1.7 | TP202 (+5 V) to GND | Climbs, well above 100 Ω | Near 0 Ω |
| 1.8 | TP203 (+3.3 V) to GND | Climbs, well above 100 Ω | Near 0 Ω |
| 1.9 | TP202 to J7 pin 1 | A few Ω (F801 PTC) | Open |
| 1.10 | SW_A / SW_B / SW_C (TP303 / TP403 / TP503), red lead, to GND | Climbs slowly toward about 6–10 kΩ. The meter charges the 2000 µF bus caps through the high-side body diode and the 6.4 kΩ bleeder. | Under 10 Ω and steady: shorted low-side MOSFET or bridge |
| 1.11 | DC_BUS (TP101), red lead, to SW_A / SW_B / SW_C | Climbs slowly, as 1.10 (through the low-side body diode) | Under 10 Ω and steady: shorted high-side MOSFET |
| 1.12 | TP301 to TP303 (GH_A to SW_A); repeat for legs B and C | About 10 kΩ | 0 Ω or open |
| 1.13 | TP302 (GL_A) to GND; repeat for legs B and C | About 10 kΩ | 0 Ω or open |
| 1.14 | TP303 to J4 pad 1; TP403 to J4 pad 2 | About 0 Ω (relay resting contacts) | Open: relay joint |
| 1.15 | TP503 to J4 pad 3 | About 0 Ω (direct) | Open |
| 1.16 | J1 pin 16 (V_BAT) to GND | About 1 kΩ | 0 Ω |
| 1.17 | J1 pins 2, 4, 6, 8, 10, 12, 27 to GND | Pull-down value (about 10 kΩ), all similar | 0 Ω |
| 1.18 | J1 pins 34, 35, 36 to GND | Not 0 Ω | 0 Ω |
| 1.19 | Every J1 odd GND pin to TP102 | 0 Ω | Open |

**Diode check:** meter on diode mode, red on GND, black on each SW pad (TP303/TP403/TP503). You should read the low-side body diode at about 0.4–0.7 V. Then red on SW, black on TP101: you should read the high-side body diode at about the same. If a pair reads 0 V both ways, there's a short.

Record every reading, and keep photos of the meter.

## Step 2: First power, board alone

**Set-up:** J1 empty. Meter on DC volts, black on TP102.

**2a. First power, 0 → 15 V, limit 50 mA**
1. Set both outputs to 0 V and both current limits to 50 mA, with tracking on. Turn the output on.
2. Turn the voltage up slowly while watching the supply's current reading. Expect:
   - A brief charging blip (1000 µF bulk caps).
   - Then a steady current of about bus ÷ 6.4 kΩ: **about 2.3 mA at 15 V.**
3. **If the supply goes into CC (current limit), turn off and go back to step 1.**

**2b. 12 V start, 15 → 20 V, limit 100 mA**
1. Raise both limits to 100 mA.
2. The isolated 12 V module (U201) starts at **about 17–18 V on the bus.** You'll see the current step up as the rails come on.
3. **Expect about 10–30 mA total at 20 V.** This is an estimate; record what you actually see.
4. If it pins at 100 mA, turn off. Check for a rail short, or a backwards U203 or U202.

**2c. Rail checks at 36 V (18 V per output)**

| # | Measure | Expect |
|---|---|---|
| 2.1 | TP201 | 12.0 V ±5% |
| 2.2 | TP202 | 5.0 V ±5% |
| 2.3 | TP203 | 3.30 V ±3% |
| 2.4 | J7 pin 1 | About 5 V |
| 2.5 | J1 pin 16 (V_BAT) | Bus ÷ 17.9: **2.01 V at 36 V** |
| 2.6 | J1 pins 18, 20, 22 (I_BAT, I_LEG_A, I_LEG_B) | About 1.435 V each (sensor zero) |
| 2.7 | J1 pins 34, 35, 36 (Halls, J7 open) | About 3.3 V each |
| 2.8 | TP302, TP402, TP502 (GL) | 0 V |
| 2.9 | TP303, TP403, TP503 (SW) | Floating; anywhere from 0 to bus is normal, with no load |
| 2.10 | Supply current | Record it |

Rows 2.1–2.3 pass the **Power Rails** validation row.

**2d. Bus sweep:** step the bus through 30, 33, 36, 39 and 42 V (15, 16.5, 18, 19.5 and 21 V per output). At each one, record:
- The bus measured at TP101
- V_BAT at pin 16
- Supply current

V_BAT ÷ TP101 should stay at 1/17.9 (0.0559) within 1%. This is the raw data for **Bus Voltage Sensing.**

**2e. Heat check:** after 2 minutes at 36 V, nothing should be warm. Hover a fingertip near U201, U202, U203, U603 and the drivers rather than touching them.

**2f. Hall inputs:** with a 22 AWG jumper, short J7 pin 2 to pin 5 (GND).
- **Only J1 pin 34 should drop to 0 V.**
- Repeat with J7 pin 3 (pin 35) and J7 pin 4 (pin 36).
- **Never short J7 pin 1 (+5 V) to anything.** F801 would trip, but don't test it.

Turn the bus off. Wait until TP101 reads under 5 V before touching anything. The bleeder takes about 30 s.

## Step 3: Mode relays (no LaunchPad)

1. Bus 36 V, limit 150 mA.
2. Jumper **TP203 (+3.3 V) to J1 pin 27 (K_XFMR_CMD).** Use 22 AWG, touching or hooking onto the header pin.
3. **Both K701 and K702 click.**
   - Supply current rises by **about 25–30 mA** (two 12 V coils at about 33 mA each, seen from the 36 V input).
   - Q701's drain (the coil low side) drops to about 0 V.
4. Remove the jumper. **Both release,** and the current falls back.
5. Repeat 5 times. Every time should be clean.

This covers the hardware half of **Mode Relays.**

## Step 4: Gate drivers, static (no LaunchPad)

J4 and J5 are empty, so the switch nodes have no load. A working leg draws almost nothing from the supply.

**Set-up:**
- **Supply:** 10 V on each output with tracking on, so a **20 V** bus. **100 mA** limit on both.
- **Relays off:** no jumper on J1 pin 27.
- **Jumper:** a male–female jumper, with the female end pushed onto the J1 pin and the male end touched to the **+3V3** pad.
  - The low-side inputs are J1 pins **4 (AL), 8 (BL) and 12 (CL)**: the 2nd, 4th and 6th pins from the left in the top row (the row along the board edge).
  - The pins next to each one are other PWM inputs, and the pins below them are GND. **One pin at a time.**
- **Meter:** black on **GND**.

| # | Jumper +3V3 to | Expect |
|---|---|---|
| 4.A1 / 4.A2 | J1 pin 4 | **GL_A** about **12 V**; supply current doesn't jump |
| 4.B1 / 4.B2 | J1 pin 8 | **GL_B** about **12 V**; supply current doesn't jump |
| 4.C1 / 4.C2 | J1 pin 12 | **GL_C** about **12 V**; supply current doesn't jump |

**If GL stays at 0 V,** measure on that leg's gate driver (U301 / U401 / U501) with the jumper on:

| Pin | Should read | Location on the chip (J1 along the top edge) |
|---|---|---|
| 6 (LI) | 3.3 V | Right side, 3rd from the top |
| 1 (VDD) | 12 V | Top left |
| 7 (GND) | **0 V** | Right side, 2nd from the top |
| 8 (LO) | 12 V | Top right |

A reading of about 4 V on pin 7 means its GND joint is open: reflow it. If pin 8 reads 12 V but GL doesn't, check:
- The gate resistor and gate pull-down: 10 Ω (code 100) and 10 kΩ (code 103). They may be swapped.
- That the DNP diode spot next to the driver is empty.

**Stop at once if the supply current jumps toward the limit:** that means a short or a bridge.

With the step 1 body-diode checks (1.20/1.21) passed, this shows each driver, gate resistor and gate joint works, and that the MOSFET's drain and source joints are good. MOSFET switching, including the high side, is checked in step 6, where PWM keeps the bootstrap capacitor charged. This step covers the static part of **Gate Drivers**.

## Step 5: LaunchPad connected

**Prerequisite:** 15 female–female (or male–female) jumper wires, and the firmware already flashed (`make load-flash` in `secondary/firmware/`).

1. **Power the LaunchPad from USB only,** with its JP1 power shunts fitted. **J3 not connected:** never power the LaunchPad from USB and J3 at once.
   - **Remove the LaunchPad's J15 shunt ("External VREF").** The firmware uses the internal ADC reference; with J15 fitted, the on-board 3.0 V reference overrides it and every reading comes out at about 0.55 × the true value.
2. **Wire J1 to the LaunchPad** using [launchpad_adapter.csv](../hardware/launchpad_adapter.csv):
   - The 14 signals.
   - **GND on ribbon pins 21 → LaunchPad J6:60 and 23 → J7:62.**
   - Leave the other ribbon grounds open.
   - Double-check pins 2–12. A swapped H/L only matters once switching starts.
3. **Power order:**
   - On: LaunchPad USB first, then the bus.
   - Off: the bus first, then USB.
4. **Start the logger:**
   ```bash
   python3 firmware/tools/console.py --note bringup
   ```
   - At boot the firmware zeros the current sensors. That should now pass with no fault, because the inputs are driven.
   - If it reports a fault: type `zero`, then `clr`.
5. **Telemetry:** type `t`. Then, at 30 / 33 / 36 / 39 / 42 V, compare the firmware's bus reading with the meter at TP101.
   - **Pass: within 0.5 V.**
   - The CSV in `secondary/validation/logs/` is the evidence for **Bus Voltage Sensing.**
6. **Under-voltage:** lower the bus to 27 V and record what the console reports. The firmware's 28 V limit may only act while a run is active, so an idle board may show nothing.
7. **Relays from firmware:** `mode d` → both relays click and the console prints "mode: DAB". `mode m` → they release. This completes **Mode Relays.**
8. **Halls from firmware:** short the J7 inputs as in step 2f. The Hall field in the telemetry should change, one bit per input.
9. **Current-sensor zeros:** at idle the I_LEG and I_BAT readings should sit within ±0.1 A of 0.
10. `s` to stop, `t` to turn telemetry off, then power down in order.

## Step 6: PWM switching with the scope

**Command:** `ol 0 0` (open loop, zero amplitude) holds all three legs at a fixed 50 % duty, 20 kHz. `s` stops it. It refuses to start below the 28 V undervoltage limit, so this step runs at 30 V.

**Set-up:**
- Bus **30 V**, limit 150 mA. J4 and J5 empty, LaunchPad connected as in step 5.
- Probe ratio **10:1 on every channel used** (set per channel: [n] → Probe). All probe grounds on **board GND**, never on SW or GH.
- Trigger mode **Normal**; freeze each capture with [Run/Stop] before lifting the probes, then save a PNG.
- **Probe only the flat test pads, and tape over the six MOSFET tabs first.** The tabs are live (DC_BUS on the high side, SW on the low side) and sit right beside the pads; a slipped tip shorts them and dumps the bus capacitors.

| Row | Probe | Pass |
|---|---|---|
| 6.A1 / 6.B1 / 6.C1 | SW_A / SW_B / SW_C, 10 µs/div, trigger on SW rising | Clean 0 ↔ bus square wave, 20 kHz, ≈50 % duty |
| 6.G1 / 6.G2 | GL_A and GH_A (both to GND) | GL top ≈12 V; GH top ≈ bus + 12 V; never high together |
| 6.D1 | GH_A (CH1), GL_A (CH2), 200 ns/div, trigger GH falling | Delay GH falling → GL rising ≈300 ns. Set CH1's measurement threshold to 35 V absolute: GH to GND falls in two steps and the default 50 % catches the second (the SW drop). |
| 6.D2 | Supply display | Current with `ol 0 0` running is only slightly above idle (no shoot-through on either edge) |

Photos of the scope screen (taken without a USB stick) are in `secondary/validation/scope/step6/`, named by row.

The other dead-time edge (GL off → GH on) is the same by construction (`pwm.c` `set_compare`: CMPB = CMPA − `DT_TICKS` on an up-down count), so it is not captured separately. Switch-node overshoot is checked later, under load, at the J4 pins instead of beside the MOSFETs.

**Faults found here:** leg B did not switch until U401 was reflowed; after that SW_B only reached ≈10 V because GH_B was capped at 12 V (bootstrap not lifting: C402 / U401 pins 1–2). If a high side tops out at about 12 V to GND, check the bootstrap capacitor joints and for a pin 1–2 bridge.

---

## What this does not cover yet

All of these are now covered by [verification-plan.md](verification-plan.md) and `results/secondary_verification.xlsx`.

| Validation row | Blocked by |
|---|---|
| Overcurrent Protection / OC margin | A firmware option to lower the trip threshold, plus a load. The FSR asks for a 100 ns response, against the 1 ms in the plan. |
| Current Sensors, full 0–5 A | A sensor-path set-up on the E36311A 6 V / 5 A output, and heavier leads |
| Motor Drive, Hall + `cal` | Motor leads in J4, the Hall lead on J7, the pack fuse |
| DAB, Charging, Reverse-flow fault | Magnetics, primary board, a supply over 1 A or the pack |
| PCB Thermal | Sustained high-current running |

## Results log

| Step | Reading | Pass/Fail | Photo / file |
|---|---|---|---|
| 1.1 | | | |
| … | | | |
