# Firmware

Bare-metal CPU1 project for the F28P65x LaunchPad, built with the TI C2000 compiler and C2000Ware driverlib. There is no CCS project.

```bash
make        # builds build/iobc_cpu1_ram.out (RAM image, for JTAG loading)
```

Load it with DSLite; the paths are in [AGENTS.md](../AGENTS.md). DSS does not run on Apple Silicon.

## Status

`src/main.c` is an early bring-up skeleton written for the superseded P2 board, and has never been run on hardware. It sets up:
- the system clock
- SCI-A text output over the XDS110 USB UART
- ePWM5/6/7 at 20 kHz in up-down count mode with 500 ns deadband and outputs held low
- ADC sampling
- a GPIO32 fault input

Before using it with the Rev N board:
- **Remove the GPIO32 fault input.** Ribbon pin 37 (SEC_FAULT_N) no longer exists.
- **Remove the phase-C current channel.** Only I_LEG_A, I_LEG_B, I_BAT and V_BAT exist (see the pin map in [the baseline](../docs/planning/SECONDARY_BOARD_BASELINE.md)).
- **Update the scaling:** current V = 1.4348 V + 0.043478 V/A × I; V_BAT = bus / 17.9. Match the ADC reference setting (LaunchPad J15 fitted = 3.0 V external).
- **Add CMPSS trips** on the currents and V_BAT, wired to the ePWM one-shot trip zones. Test them with the bridges unpowered before any bus voltage is applied.
- **Add** Hall six-step commutation, the K_XFMR_CMD mode sequencing (both bridges off, motor stopped, then transfer), and the phase-shifted PWM for the DAB.
