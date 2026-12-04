# ECEN404 2026FA Matrix 1: integrated onboard battery charger (IOBC) for an electric scooter

Texas A&M ECEN 403/404 capstone, 2026. Team 14, Matrix 1: Blake Hallam, Oscar Rubio, John Dusterhoff, Connor Cottongame. Sponsor: Prof. Prasad Enjeti. TA: Sabyasachi Gupta.

An electric scooter normally carries a separate charger. This project removes it by reusing the scooter's motor drive as part of the charger. The approach follows *A New Integrated Onboard Battery Charger for Electric Scooters* (Enjeti et al., INTELEC 2024).

![System block diagram: charging and drive modes](docs/figures/system_block_diagram.png)

## How it works

- **Charging:** a matrix converter turns 120 V, 60 Hz mains directly into a 100 kHz high-frequency waveform, with no intermediate DC link. A high-frequency transformer provides isolation. On the battery side, two legs of the scooter's traction inverter act as an active rectifier and charge the 10S Li-ion pack (30–42 V).
- **Driving:** relays return those inverter legs to the hub motor, and the same three-phase inverter drives the motor from the pack.
- **Control:** a TI C2000 F28P65x controls both sides over a 40-pin ribbon interface.

## Subsystems

| Folder | Subsystem | Owner |
|---|---|---|
| [`primary/`](primary/README.md) | Primary side: AC input and sensing, matrix converter, high-frequency transformer | Blake Hallam, Oscar Rubio, John Dusterhoff |
| [`secondary/`](secondary/README.md) | Secondary side: three-phase inverter, active rectifier and mode relays, current and voltage sensing, C2000 firmware | Connor Cottongame |

Each folder has its own README with design files, status and validation.
