# Firmware

Bare-metal CPU1 project for the F28P65x LaunchPad, built with the TI C2000 compiler and C2000Ware driverlib. There is no CCS project.

```bash
make        # builds build/iobc_cpu1_ram.out (RAM image, for JTAG loading)
```

Load it with DSLite; the paths are in [AGENTS.md](../AGENTS.md). DSS does not run on Apple Silicon.

## Status

`src/main.c` is the early P2 bring-up skeleton. On 1 October 2026 it built with CCS 21.0.1 / C2000Ware 26.02, loaded with DSLite and printed raw ADC counts over SCI-A on a bare LaunchPad. It is not written for Rev N (it has the old GPIO32 fault input and a phase-C current channel) and will be replaced by the plan below.

## Rev N firmware plan

Written for the real boards; each part is checked on hardware during bring-up, not against simulated inputs. Pins, CMPSS inputs and scaling are in the [internal ICD](../docs/hardware/INTERNAL_ICD.md).

### Structure
- Fresh CPU1 project: board pins and scaling, PWM and trips, measurements, motor, DAB, serial commands.
- RAM build for JTAG debugging and a flash build (`28p65x_generic_flash_lnk_cpu1.cmd`) so the LaunchPad runs from the pack alone.
- Serial commands and scaled telemetry (A, V, Hall state, trip cause) over SCI-A.

### Protection (written first)
- CMPSS trips: I_LEG_A (CMPSS2), I_LEG_B (CMPSS7) and I_BAT (CMPSS8) in both directions; secondary V_BAT (CMPSS10) and primary V_BAT (CMPSS4) overvoltage. CMPSS5, 6 and 11 stay disabled.
- All trips go through ePWM X-BAR TRIP4 to one-shot trips on ePWM1, 2, 5, 6 and 7, so any fault stops both boards. Digital filter about 0.5 µs in place of the omitted RC filters.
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
- Bench set-up A (dummy load): commanded phase shift, slow ramp from 0°, limited to ±90°.
- Bench set-up B (charging): PI on I_BAT sets the phase shift, up to 1.5 A, tapering near the stop voltage. Primary runs only while its V_BAT is at least 20 V.

### Starting values (decided 1 October 2026)

| Item | Value | Note |
|---|---|---|
| Charge stop | 40 V | Raise to 41 V (baseline value) after the first charging runs |
| Dead time | 300 ns, both modes | Adjust after viewing the switch node |
| Leg current trips | ±8 A | 5 A motor limit, 5 A DAB peak |
| I_BAT trip | ±8 A | |
| Secondary V_BAT trip | 45 V | 42 V full pack |
| Primary V_BAT trip | 48 V | About 40 V supply |
| Hall table | Filled by `cal` | |
| Flash build | Now | |

### First powered test
Safety layer and PWM on the assembled board with the bus off: gate signals, dead time and a forced trip.
