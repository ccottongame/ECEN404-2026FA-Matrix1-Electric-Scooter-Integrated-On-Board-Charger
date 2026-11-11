# SPS DAB model

`iobc_sps_dab.plecs` is an ideal single-phase-shift DAB. Two 50 %-duty bridge voltages act across a transfer inductance, with everything referred to the secondary. Open it in PLECS Standalone and press Run.

The default parameters are the Rev N Stage 2 bench point:

| Parameter | Default | Meaning |
|---|---|---|
| `Vp` | 40 V | primary DC bus (bench supply, second board) |
| `Vs` | 38 V | secondary DC bus (load or pack) |
| `n` | 1 | turns ratio Np / Ns |
| `fs` | 100 kHz | switching frequency |
| `Lsec` | 20 µH | total series (leakage + external) inductance, secondary-referred |
| `phi` | 0.765 rad (44°) | phase shift; positive sends power to the secondary |

At this point the ideal model gives about 70 W, 2.6 A peak and 2.2 A RMS inductor current. The maximum transfer (phi = 90°) is about 95 W.

The same operating point can be checked by hand with the SPS power equation, P = Vp·Vs·φ(π − φ) / (2π²·f·L·n), which the DAB sweep sheet in [`validation/results/secondary_verification.xlsx`](../validation/results/secondary_verification.xlsx) uses.

What the model leaves out: device switching (body diodes, Coss, deadtime), magnetizing current, core loss, winding resistance, and start-up behaviour. It shows the current shape and power transfer, not efficiency or soft switching.
