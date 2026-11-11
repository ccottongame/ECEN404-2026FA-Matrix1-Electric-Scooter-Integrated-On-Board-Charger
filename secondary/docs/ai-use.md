# How I used AI on this project

I used Claude (Anthropic's AI model, through Claude Code) throughout this project: for schematic and PCB design, firmware, analysis and documentation. Capstone encourages using AI tools, so I leaned on it heavily. This page explains how the work was split between Claude and me, and how I checked its output.

## What Claude did

- **Drafted the KiCad schematic and routed the PCB,** working through scripts and the KiCad tools, and ran ERC and DRC.
- **Wrote all of the firmware and code** in this repository, to my specifications.
- **Wrote the helper scripts:** schematic checker, BOM builder, 3D model generator, console logger.
- **Researched options and checked datasheets and TI reference designs** when I asked, and explained trade-offs.
- **Drafted most of the documents:** the READMEs, the baseline, the ICD, and the bring-up and verification procedures and workbooks.

## What I did

- **Set the direction and made the calls.**
  - Claude proposed options; I decided what the board had to do and what to cut. That included keeping it simple, cheap and hand-solderable, and making it run from the battery alone.
  - I reviewed and approved the schematic and BOM before ordering, and pushed back when its output was wrong or over-built.
- **Ordered the PCB and parts.**
- **Assembled everything by hand** with a soldering iron, block by block, including reworking the 5 V regulator and repairing a damaged sensor track with a bodge wire. I cut the scooter's motor and Hall leads and fitted new connectors.
- **Did all the bring-up and debugging on the bench:**
  - bad solder joints on two gate drivers and a current sensor;
  - an open Hall pull-up;
  - a bootstrap fault;
  - a damaged track;
  - wiring and scope set-up mistakes;
  - two ADC configuration problems that I narrowed down with the meter.

  Claude helped me interpret readings and decide where to probe next. The probing, rework and measurements were mine.
- **Ran every test and took every measurement in [`secondary/validation/`](../validation/README.md).**

Two calls shaped the whole project. Both came from me:
- **Modular, independently testable boards** instead of a single all-or-nothing integration: *"I think what will actually make the pivot work is the modularity."*
- **A second copy of this same board as the DAB primary,** so the charger can be tested on the bench without depending on any other board: *"I really want to look into using the same board as the primary."*

## How I checked Claude's work

I checked its output before anything went to fabrication or onto the hardware:
- **A connectivity checker** ([`secondary/hardware/tools/check_schematic.py`](../hardware/tools/check_schematic.py)) compares 296 pins against the intended circuit. It runs alongside a clean ERC and a DRC with schematic parity.
- **Part choices were checked against the actual datasheets.** That caught real problems. For example, one logic part no longer guaranteed the power-off behaviour the design relied on, and it was swapped.
- **I caught and corrected its mistakes:** a requirement an earlier session had added with no reason behind it, wrong values, and details in draft slides that didn't match what I had actually measured.
- **The final check is hardware:** 101 bring-up checks and the verification tests compare every design number with a measurement on the real board.

## What I took away

Claude let me get much further in a few weeks than I could have on my own. It still needed clear direction, and I had to catch its mistakes and verify everything on real hardware. Most of my time went to that verification and debugging, and it's where I learned the most.

## Records

- **[`history`](https://github.com/ccottongame/IOBC/tree/history) branch:** commits from 23 September to 1 October 2026, while the design took shape.
- **Measurements:** scope captures and timestamped run logs in [`secondary/validation/`](../validation/README.md).
- **AI sessions:** I've kept the full, dated Claude Code session records and can share them on request.
