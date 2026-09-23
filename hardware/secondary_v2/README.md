# Secondary board Rev M (reference only)

Superseded by Rev N in [`../secondary_v3`](../secondary_v3/README.md). Do not route, modify or fabricate this board.

This folder keeps only the Rev M CAD:
- the hierarchical schematic (`secondary_v2.kicad_pro` / `secondary_v2.kicad_sch`)
- the routed 170 × 115 mm four-layer PCB (`secondary_v2_rev_m.kicad_pcb` with its own project and rules)
- the project libraries

Use it for layout ideas: the gate-drive loop, bus ceramics under the FET pairs, and the TO-220 row along one edge. Its reviews, reports, generators and manufacturing exports were removed on 23 September 2026. They remain in the local `pre-cleanup-snapshot` git branch.

Rev M assumed a 54 V / 57 V bus from a mislabelled charger, and Phoenix terminal blocks, CSD19535KCS FETs, three 1000 µF capacitors and an onboard sensor overcurrent path. None of those carry into Rev N.
