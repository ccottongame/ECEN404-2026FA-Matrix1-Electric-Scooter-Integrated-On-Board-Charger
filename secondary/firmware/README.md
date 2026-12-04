# Firmware

Bare-metal CPU1 firmware for the F28P65x LaunchPad driving the Rev N secondary board and, in DAB mode, a second Rev N board as the primary. Built with the TI C2000 compiler and C2000Ware driverlib; there is no CCS project. Tool paths (CCS 21.0.1 compiler 25.11.1, C2000Ware 26.02, DSLite) are set at the top of the `Makefile`; override them on the command line if yours differ.

```bash
make              # RAM and flash images: build/ram/iobc.out, build/flash/iobc.out
make load         # load the RAM image with DSLite and run (lost on reset)
make load-flash   # program and verify flash, then run (boots from flash: S3 both up, the default)
python3 tools/console.py --note "what this run is"   # console that logs the run
make load-hil      # processor-in-the-loop image (RAM only, gates held off)
python3 tools/hil_run.py   # runs the seven charging tests against it and writes the record
```

Serial port: the LaunchPad's XDS110 UART (`/dev/cu.usbmodem…` on macOS), 115200 8N1. Type `h` for the commands. A space on an empty line stops everything. `tools/console.py` (needs pyserial) logs every line and command with timestamps to `secondary/validation/logs/<time>_<note>.txt`, telemetry columns to the matching `.csv`, and sends the stop when you press Ctrl-C.

| File | Contents |
|---|---|
| `src/board.h` | Pins, scaling, trip levels, limits, gains, calibration results |
| `src/pwm.c` | ePWM legs, dead time, sync and phase shift, trips |
| `src/sense.c` | ADC sampling, CMPSS trips and current zeros |
| `src/motor.c` | Hall six-step drive and Hall calibration (`cal`) |
| `src/dab.c` | DAB open-loop phase and charge control |
| `src/cli.c` | Serial commands and output |
| `src/main.c` | Start-up, control ISR, faults, mode transfer, telemetry |
| `src/hil.c` | Processor-in-the-loop model (`make hil` only): matrix-fed DAB, transformer and 10S pack, in the control ISR in place of the ADC readings |
| `ram_cpu1.cmd` | RAM linker file (TI's generic one has too little room for constants) |
| `tools/console.py` | Serial console and run logger |
| `tools/hil_run.py` | Processor-in-the-loop test runner: tests M1–M7, writes `.md`, `.txt` and plots to `secondary/validation/pil/` |

## Status

Running on the Rev N secondary (3 December 2026, final demo). Builds without warnings; the flash image programs, verifies and boots.

- Motor: Hall table and sensor signs from `cal` (5 November) are in `board.h`. Closed-loop `run` works in both directions; peak start-up phase current 2.51 A at `run 1`; control ISR worst case 6.48 µs while running, against a 50 µs budget.
- Protection: a leg over-current trip at a lowered 2 A level (`set trip ileg 2`) stops all PWM within 0.81 ms of the start. `set trip` lowers a trip level for testing (idle only, never above the `board.h` default; reset restores it). `ipk` reports the largest leg current since it was last read.
- Mode transfer: `mode d` is refused while running or while the wheel coasts, and accepted after 0.5 s still.
- Charging (`chg`) with the matrix primary: verified processor-in-the-loop, not yet run on hardware (needs the integrated primary). The `hil` build runs the unchanged control code at 20 kHz with the ADC readings replaced by an on-chip model of the matrix converter (120 V rms, 60 Hz, chopped straight to 100 kHz), the transformer (3.25:1 as designed, or 1:1 for the 60 V prototype) and a 10S pack; the model reads the phase shift back from the ePWM registers and the gates stay tripped. 7 of 7 tests pass in each configuration: power factor 0.9998 (0.887 with the phase held fixed), CC 1.49 A for 1.5 A, stop at 39.91 V, line-loss and reversed-transformer faults, relay interlock while charging, worst ISR 8.56 µs including the model. Records are in `secondary/validation/pil/`.
- Transfer inductance: 6 µH (secondary-referred) is assumed in the model. At 6 µH the peak secondary current near the line zero crossings is about 14 A, above the 8 A leg trip; at about 15 µH it is 5.7 A. The 15 µH run passes with the gains unchanged. Measure the inductance and add series inductance before powered tests.
- ADC reference: internal 3.3 V on all three ADCs. With the external 3.0 V reference selected, this LaunchPad read 0 on every channel; the REF6230 only reaches VREFHI with a shunt on header J15, so J15 is probably empty. Fitting a shunt would allow the external reference, but nothing needs it.
- Control ISR time (`isr`), idle path: 4.2 µs from RAM, 6.0 µs from flash.
- Flash image programs, verifies and runs. An XDS110 reset (`xds110reset`) does not restart the MCU, so boot from flash at power-up is checked by unplugging USB.
- On a bare LaunchPad (no board) the floating current inputs trip the low comparators, so it reports a fault at start-up.

## Design

Pins, CMPSS inputs and scaling are in the [interface control document](../docs/interface-control.md).

### Structure
- CPU1 project in six modules: board pins and scaling, PWM and trips, measurements, motor, DAB, serial commands.
- RAM build for JTAG debugging and a flash build (`28p65x_generic_flash_lnk_cpu1.cmd`) so the LaunchPad runs from the pack alone.
- Serial commands and scaled telemetry (A, V, Hall state, trip cause) over SCI-A.

### Protection
- CMPSS trips: I_LEG_A (CMPSS2), I_LEG_B (CMPSS7) and I_BAT (CMPSS8) in both directions; secondary V_BAT (CMPSS10) and primary V_BAT (CMPSS4) overvoltage. CMPSS5, 6 and 11 stay disabled.
- All trips go through ePWM X-BAR TRIP4 to one-shot trips on ePWM1, 2, 5, 6 and 7, so any fault stops both boards. Digital filter about 2 µs in place of RC filters (0.5 µs let switching ringing false-trip low test levels).
- Boot with every PWM tripped before the pins are handed to ePWM. A trip is cleared only by command and only once the fault is gone.
- Software checks in the 20 kHz loop: undervoltage, Hall code 0 or 7, charge stop, primary held off below 20 V on its V_BAT.
- Debugger halt: PWM stops at the end of a cycle with the low sides on; hardware trips stay active.
- Current-sensor zero offsets measured at start-up with the bridges off; trip thresholds set from them.

### PWM and sampling
- ePWM1 is the master time base. Complementary pairs from two compare values, so each leg can switch, hold low side on, or be fully off.
- Motor: 20 kHz on ePWM5/6/7. DAB: 100 kHz, primary ePWM1/2, secondary ePWM5/6; leg B inverted for 180°; phase shift = sync phase offset, with a software sign for transformer polarity.
- ADC triggered from ePWM5 away from switching edges; control loop at 20 kHz in both modes.

### Motor (Stage 1)
- Six-step from the Halls; command is winding current up to 5 A. The loop never commands negative current (coast only). Stop turns all legs off.
- Current loop uses I_A or I_B, whichever is in the energised pair (leg C has no sensor).
- `cal` command: energise each of the six phase pairs at about 2 A, record the Hall code and sensor polarity, build the commutation table, and check the six codes are distinct.
- Mode change only with both bridges off, Halls unchanged for 0.5 s and currents near zero; then switch K_XFMR_CMD and wait for the relays to settle.

### DAB (Stage 2)
- Bench set-up A (DC load): commanded phase shift, slow ramp from 0°, limited to ±90°. Not yet run on hardware.
- Bench set-up B (charging): PI on I_BAT sets the phase shift, up to 1.5 A, tapering near the stop voltage. Primary runs only while its V_BAT is at least 20 V.
- Matrix source (`DAB_SOURCE SRC_MATRIX`): no DC link, so the transformer voltage follows |v_line| and falls to zero 120 times a second. The phase follows the SPS law of Huang et al. (INTELEC 2024) eq. (7), recomputed every 50 µs from the line voltage, so the line current is sinusoidal and in phase. A PI loop on the battery current averaged over one line half-cycle sets the amplitude; charging starts from zero phase (soft start). Line peak below 45 V while charging faults as line lost; power flowing the wrong way faults and names `set pol`.

### Limits and settings

| Item | Value | Note |
|---|---|---|
| Charge stop | 40 V | Raise to 41 V after the first charging runs |
| Dead time | 300 ns, both modes | Measured 295 ns |
| Leg current trips | ±8 A | 5 A motor limit, 5 A DAB peak |
| I_BAT trip | ±8 A | |
| Secondary V_BAT trip | 45 V | 42 V full pack |
| Primary V_BAT trip | 48 V | About 40 V supply |
| Hall table | From `cal`, 5 Nov 2026 | Codes 5-4-6-2-3-1 |

