"""Build the Rev N purchasing BOM (secondary + DAB primary + harness, cables, magnetics).

Run from this directory:  python3 build_bom.py
Writes ../bom/IOBC_RevN_BOM_Mouser.xlsx, ../bom/mouser_upload.csv, ../bom/lcsc_upload.csv and
../bom/mouser_first_cart.csv (the Mouser rows of sections A-D, less the jumper pack, plus the SB560 diode, as placed in the Mouser cart on 24 Sep 2026).

Prices, stock and tariff notes were read from mouser.com and lcsc.com on 23 Sep 2026. Quantities
come from the Rev N schematic BOM export (secondary) and the primary build list below.
"""

import csv
import os
import re

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'bom'))
SNAPSHOT = '23 Sep 2026'

# Mouser # -> (manufacturer, MPN, stock, tariff %, [(break qty, unit USD), ...])
MOUSER = {
    '667-EEU-FS1J102': ('Panasonic', 'EEU-FS1J102', 1943, 0, [(1, 2.93), (10, 2.01), (50, 1.60), (100, 1.46)]),
    '80-C0805C103K5R': ('KEMET', 'C0805C103K5RACTU', 1260769, 0, [(1, 0.14), (10, 0.076), (50, 0.053), (100, 0.046)]),
    '810-C3225X7R2A225K': ('TDK', 'C3225X7R2A225K230AB', 30105, 8, [(1, 0.78), (10, 0.488), (50, 0.373), (100, 0.338)]),
    '80-C1206C106K3RAUTO': ('KEMET', 'C1206C106K3RACAUTO', 2210, 0, [(1, 0.76), (10, 0.575), (100, 0.352)]),
    '187-CL21B474KAFNNNE': ('Samsung Electro-Mechanics', 'CL21B474KAFNNNE', 1229, 12, [(1, 0.11), (10, 0.05), (50, 0.035), (100, 0.03)]),
    '80-C0805C331J1G': ('KEMET', 'C0805C331J1GACTU', 21692, 0, [(1, 0.23), (10, 0.093), (100, 0.081)]),
    '80-C0805C104K5R': ('KEMET', 'C0805C104K5RACTU', 7324634, 8, [(1, 0.14), (10, 0.08), (50, 0.063), (100, 0.049)]),
    '603-CC805JKNPO9BN472': ('YAGEO', 'CC0805JKNPO9BN472', 1504, 8, [(1, 0.50), (10, 0.298), (50, 0.22)]),
    '755-RB560VM-40FHTE17': ('ROHM', 'RB560VM-40FHTE-17', 129071, 70, [(1, 0.31), (10, 0.137), (100, 0.119)]),
    '621-1N4148W-F': ('Diodes Inc.', '1N4148W-7-F', 1162529, 0, [(1, 0.18), (10, 0.077), (100, 0.067)]),
    '576-0407002.WR': ('Littelfuse', '0407002.WR', 8476, 10, [(1, 0.97), (5, 0.832), (10, 0.768), (50, 0.635)]),
    '652-MF-MSMF020-2': ('Bourns', 'MF-MSMF020-2', 34212, 21, [(1, 0.34), (10, 0.296), (50, 0.255)]),
    '710-61204021621': ('Wurth Elektronik', '61204021621', 2509, 20, [(1, 1.21), (10, 1.16), (80, 1.02)]),
    '306-S2B-XH-ALFSN': ('JST', 'S2B-XH-A(LF)(SN)', 2925, 30, [(1, 0.14), (10, 0.122), (100, 0.104)]),
    '306-S5B-XH-ALFSN': ('JST', 'S5B-XH-A(LF)(SN)', 6085, 30, [(1, 0.26), (10, 0.22), (100, 0.187)]),
    '653-G2RL-1ECFDC12': ('Omron', 'G2RL-1-E-CF-DC12', 410, 7, [(1, 4.08), (10, 3.63), (20, 3.40)]),
    '595-CSD19534KCS': ('Texas Instruments', 'CSD19534KCS', 2098, 38, [(1, 2.23), (10, 1.12), (100, 0.958)]),
    '512-FDN337N': ('onsemi', 'FDN337N', 147553, 0, [(1, 0.90), (10, 0.409), (100, 0.361)]),
    '708-RMCF2512FT10K0': ('Stackpole', 'RMCF2512FT10K0', 631, 11, [(1, 0.25), (10, 0.092), (100, 0.08)]),
    '603-RC1206FR-0716K9L': ('YAGEO', 'RC1206FR-0716K9L', 12203, 8, [(1, 0.10), (10, 0.025), (100, 0.017)]),
    '603-RC0805FR-071KL': ('YAGEO', 'RC0805FR-071KL', 2484855, 8, [(1, 0.10), (10, 0.018), (100, 0.012)]),
    '603-RC0805FR-0710KL': ('YAGEO', 'RC0805FR-0710KL', 3467751, 8, [(1, 0.10), (10, 0.021), (100, 0.012)]),
    '603-RC0805FR-0710RL': ('YAGEO', 'RC0805FR-0710RL', 119309, 8, [(1, 0.10), (10, 0.032), (100, 0.024)]),
    '603-RC1206FR-0710RL': ('YAGEO', 'RC1206FR-0710RL', 290357, 8, [(1, 0.10), (10, 0.034), (100, 0.027)]),
    '603-RC0805FR-07150RL': ('YAGEO', 'RC0805FR-07150RL', 256572, 8, [(1, 0.11), (10, 0.021), (100, 0.012)]),
    '603-RC0805FR-072K2L': ('YAGEO', 'RC0805FR-072K2L', 232669, 8, [(1, 0.10), (10, 0.021), (100, 0.012)]),
    '495-TSR1-48120WI': ('TRACO Power', 'TSR 1-48120WI', 29, 9, [(1, 17.30), (10, 16.69), (20, 16.43)]),
    '919-R-78E5.0-1.0': ('RECOM', 'R-78E5.0-1.0', 38303, 8, [(1, 4.47), (5, 4.35), (10, 4.23)]),
    '621-AZ1117CH-3.3TRG1': ('Diodes Inc.', 'AZ1117CH-3.3TRG1', 86558, 38, [(1, 0.19), (10, 0.122), (25, 0.102)]),
    '595-UCC27282QDRQ1': ('Texas Instruments', 'UCC27282QDRQ1', 75, 0, [(1, 3.51), (10, 2.65), (25, 2.43)]),
    '595-TMCS1133B2AQDVGR': ('Texas Instruments', 'TMCS1133B2AQDVGR', 52, 0, [(1, 5.87), (5, 4.95), (10, 4.60)]),
    '595-SN74LV14ADR': ('Texas Instruments', 'SN74LV14ADR', 6279, 0, [(1, 0.48), (10, 0.33), (25, 0.311)]),
    '576-0997010.WXN': ('Littelfuse', '0997010.WXN', 10, 10, [(1, 0.89), (5, 0.807), (10, 0.727)]),
    '576-0FHM0003ZXJU': ('Littelfuse', '0FHM0003ZXJU', 717, 30, [(1, 5.73), (5, 5.36), (10, 5.17)]),
    '306-XHP-2': ('JST', 'XHP-2', 422648, 30, [(1, 0.10), (10, 0.059), (25, 0.053)]),
    '306-XHP-5': ('JST', 'XHP-5', 156800, 30, [(1, 0.10), (10, 0.072), (25, 0.065)]),
    '485-1988': ('Adafruit', '1988', 111, 0, [(1, 2.95)]),
    # not needed (section J): kept so the decision stays on record
    '426-FIT0583': ('DFRobot', 'FIT0583', 15, 30, [(1, 5.25)]),
    '392-101676': ('Soldered Electronics', '555062', 337, 8, [(1, 0.54), (10, 0.507)]),
    '392-101675': ('Soldered Electronics', '555061', 530, 8, [(1, 0.54), (10, 0.507)]),
    '485-4559': ('Adafruit', '4559', 74, 0, [(1, 9.95)]),
    '306-SXH-001T-P0.6': ('JST', 'SXH-001T-P0.6', 1012385, 11, [(1, 0.13), (10, 0.049), (25, 0.041), (100, 0.037)]),
    '485-3111': ('Adafruit', '3111', 26, 0, [(1, 19.95)]),
    '485-350': ('Adafruit', '350', 103, 0, [(1, 62.44)]),
    '854-PR3U': ('BusBoard Prototype Systems', 'PR3U', 22, 11, [(1, 11.50), (10, 10.93)]),
    '200-SSW11001TD': ('Samtec', 'SSW-110-01-T-D', 2234, 11, [(1, 1.91), (100, 1.69)]),
    '306-B2BXHALFSNP': ('JST', 'B2B-XH-A(LF)(SN)', 5121, 11, [(1, 0.10), (10, 0.087), (100, 0.075)]),
    '603-MFR-25FBF52-33R': ('YAGEO', 'MFR-25FBF52-33R', 4451, 30, [(1, 0.10), (10, 0.042), (25, 0.031), (100, 0.027)]),
    '603-MFR-25FBF52-1K8': ('YAGEO', 'MFR-25FBF52-1K8', 77459, 30, [(1, 0.10), (10, 0.042), (25, 0.031), (100, 0.027)]),
    '80-C315C331J1G': ('KEMET', 'C315C331J1G5TA', 8172, 0, [(1, 0.50), (10, 0.255), (100, 0.174)]),
    '306-ASXHSXH22K203': ('JST', 'ASXHSXH22K203', 243, 0, [(1, 0.82), (10, 0.698), (25, 0.655), (50, 0.624)]),
    '485-5837': ('Adafruit', '5837', 111, 0, [(1, 9.95)]),
    '871-B66358GX187': ('TDK', 'B66358GX187', 26523, 0, [(1, 2.31), (10, 1.60), (25, 1.37)]),
    '871-B66358G0500X187': ('TDK', 'B66358G0500X187', 5265, 0, [(1, 2.62), (10, 1.81), (25, 1.55)]),
    '871-B66359W1013T1': ('TDK', 'B66359W1013T1', 4033, 35, [(1, 1.81), (10, 1.64), (20, 1.58)]),
    '474-PRT-11363': ('SparkFun', 'PRT-11363', 105, 0, [(1, 18.92)]),
    '392-108464': ('Soldered Electronics', '555085', 153, 8, [(1, 5.30), (10, 4.98)]),
    '625-SB560A-E3': ('Vishay', 'SB560A-E3/54', 3724, 38, [(1, 1.34), (10, 0.625), (100, 0.555)]),
    '588-L100J50RE': ('Ohmite', 'L100J50RE', 405, 0, [(1, 24.91), (10, 18.56), (25, 16.75)]),
    '728-FM1307-3005-A': ('RAF Electronic Hardware', 'FM1307-3005-A', 190, 0, [(1, 0.66), (10, 0.471), (100, 0.377)]),
    '608-RM3X6MM2701': ('APM Hexseal', 'RM3X6MM 2701', 29650, 0, [(1, 0.51), (10, 0.473), (25, 0.404)]),
    '595-LAUNCHXL-F28P65X': ('Texas Instruments', 'LAUNCHXL-F28P65X', 0, 0, [(1, 0.0)]),
}

# LCSC # -> same shape as MOUSER (tariff unknown: shown as 0, LCSC adds duty at checkout)
LCSC = {
    'C3040689': ('Changzhou Amass', 'XT90PW-M.G.Y', 12125, 0, [(1, 0.8354), (10, 0.7858), (200, 0.6577)]),
    'C428722': ('Changzhou Amass', 'XT60PW-F', 3457, 0, [(1, 0.6469), (10, 0.6091), (250, 0.4811)]),
    'C2913282': ('Changzhou Amass', 'XT30PW-F20.G.Y', 18898, 0, [(1, 0.3345), (10, 0.3169), (30, 0.2801)]),
    'C19268035': ('Changzhou Amass', 'MR30PW-F20.G.Y', 7597, 0, [(1, 0.4672), (10, 0.4395), (500, 0.3679)]),
    'C3040691': ('Changzhou Amass', 'XT90S-F.G.Y', 2810, 0, [(1, 1.0657), (10, 1.0495), (30, 1.0334)]),
    'C3040685': ('Changzhou Amass', 'XT90H-F.G.Y', 6055, 0, [(1, 0.5891), (10, 0.5516), (200, 0.4569)]),
    'C99101': ('Changzhou Amass', 'XT30U-M', 82280, 0, [(5, 0.2298), (50, 0.2145)]),
    'C99873': ('Changzhou Amass', 'MR30-M', 19846, 0, [(1, 0.3585), (10, 0.3361)]),
    'C5334533': ('Changzhou Amass', 'XT60H-M', 187874, 0, [(1, 0.3835), (30, 0.3444)]),
}
MOUSER.update(LCSC)
MIN_QTY = {'C99101': 5}

REQ, OPT, OWNED, DROPPED = 'Required', 'Optional', 'Owned', 'Not needed'
FIRST_CART_PARTS = ('625-SB560A-E3',)  # single rows from other sections in that cart
FIRST_CART_SKIP = ('485-5837',)  # rows of those sections left out of that cart (lab or own stock)
FIRST_CART = ('A', 'B', 'C', 'D')  # sections whose Mouser rows went into the first Mouser cart (24 Sep 2026)
SPARE_USD = 0.0  # extra spend accepted to reach the next price break (0: only when strictly no dearer)

# (section, refs / use, description, Mouser #, qty secondary, qty primary, qty other, spares, status, notes)
LINES = [
    # ---------------------------------------------------------------- board parts
    ('A  Board parts', 'C101, C102', '1000 µF 63 V low-ESR electrolytic, 16 mm radial', '667-EEU-FS1J102', 2, 2, 0, 0, REQ, ''),
    ('A  Board parts', 'C103', '10 nF 50 V X7R 0805', '80-C0805C103K5R', 1, 1, 0, 0, REQ, ''),
    ('A  Board parts', 'C201, C303-C305, C403-C405, C503-C505', '2.2 µF 100 V X7R 1210', '810-C3225X7R2A225K', 10, 7, 0, 0, REQ,
     'Primary omits C503-C505 (leg C).'),
    ('A  Board parts', 'C202-C204, C301, C401, C501', '10 µF 25 V X7R 1206', '80-C1206C106K3RAUTO', 6, 3, 0, 0, REQ,
     'SUBSTITUTE for Samsung CL31B106KAHNNNE (Mouser backorder to Jan 2027). Same value, voltage, dielectric and size. '
     'Primary omits C203, C204 (no 5 V / 3.3 V loads) and C501 (leg C).'),
    ('A  Board parts', 'C302, C402, C502', '470 nF 25 V X7R 0805 (bootstrap)', '187-CL21B474KAFNNNE', 3, 2, 0, 0, REQ, ''),
    ('A  Board parts', 'C601, C611, C621, C804', '100 nF 50 V X7R 0805', '80-C0805C104K5R', 4, 0, 0, 0, REQ, 'Primary: no current sensors, no Hall buffer.'),
    ('A  Board parts', 'C801-C803', '4.7 nF 50 V C0G 0805 (Hall filter)', '603-CC805JKNPO9BN472', 3, 0, 0, 0, REQ,
     'SUBSTITUTE for KEMET C0805C472J5GACTU: same spec (C0G, 5 %, 50 V), about 40 % cheaper.'),
    ('A  Board parts', 'D701', '1N4148W 75 V diode, SOD-123 (relay flyback)', '621-1N4148W-F', 1, 0, 0, 0, REQ, ''),
    ('A  Board parts', 'F101, F201', '2 A slow-blow fuse 1206, 63 VDC', '576-0407002.WR', 2, 1, 0, 2, REQ, 'Primary has no F101 (no J6).'),
    ('A  Board parts', 'F801', '0.2 A hold PTC 1812 (Hall supply)', '652-MF-MSMF020-2', 1, 0, 0, 0, REQ, ''),
    ('A  Board parts', 'J1', '40-pin 2.54 mm shrouded header (ribbon)', '710-61204021621', 1, 1, 0, 0, REQ, ''),
    ('A  Board parts', 'J2', 'XT90 male, PCB right angle (battery / DC input)', 'C3040689', 1, 1, 0, 0, REQ,
     'LCSC. Replaces XT60PW-M (out of stock everywhere checked). Mates with the XT90-S anti-spark plug on the pack.'),
    ('A  Board parts', 'J4', 'MR30 female, PCB right angle (motor)', 'C19268035', 1, 0, 0, 0, REQ,
     'LCSC. F20 variant of MR30PW-FB: check pin length against the Amass drawing before layout.'),
    ('A  Board parts', 'J5', 'XT30 female, PCB right angle (transformer)', 'C2913282', 1, 1, 0, 0, REQ,
     'LCSC. F20 variant of XT30PW-F: check pin length against the Amass drawing before layout.'),
    ('A  Board parts', 'J6', 'XT60 female, PCB right angle (fused bus out)', 'C428722', 1, 0, 0, 0, REQ,
     'LCSC. The primary does not fit J6 unless the auxiliary-input change is adopted.'),
    ('A  Board parts', 'J3', 'JST XH 2-pin side entry (5 V to controller)', '306-S2B-XH-ALFSN', 1, 0, 0, 0, REQ,
     'Primary: not fitted (the secondary powers the LaunchPad).'),
    ('A  Board parts', 'J7', 'JST XH 5-pin side entry (Hall)', '306-S5B-XH-ALFSN', 1, 0, 0, 0, REQ, ''),
    ('A  Board parts', 'K701, K702', 'SPDT 16 A relay, 12 V coil', '653-G2RL-1ECFDC12', 2, 0, 0, 0, REQ,
     'SUBSTITUTE for G2RL-1-E DC12 (Mouser backorder to Dec 2026). -CF is the flux-protected version: same footprint and coil. '
     'Primary: not fitted, wire link pad 11 to pad 14 on each relay footprint.'),
    ('A  Board parts', 'Q301, Q302, Q401, Q402, Q501, Q502', '100 V N-MOSFET CSD19534KCS, TO-220', '595-CSD19534KCS', 6, 4, 0, 0, REQ,
     'Order qty 12 costs the same per unit as 10.'),
    ('A  Board parts', 'Q701', '30 V N-MOSFET, SOT-23, 2.5 V-rated gate (relay driver)', '512-FDN337N', 1, 0, 0, 0, REQ,
     'SUBSTITUTE for AO3400A (Alpha & Omega is not sold by Mouser). Same G-S-D pinout.'),
    ('A  Board parts', 'R101', '10 kΩ 1 W 2512 (bleeder)', '708-RMCF2512FT10K0', 1, 1, 0, 0, REQ,
     'SUBSTITUTE for YAGEO RC2512FK-0710KL (Mouser backorder to Oct 2026).'),
    ('A  Board parts', 'R102', '16.9 kΩ 1 % 1206 (V_BAT divider)', '603-RC1206FR-0716K9L', 1, 1, 0, 0, REQ, ''),
    ('A  Board parts', 'R103, R602, R612, R622, R802, R805, R808', '1 kΩ 1 % 0805', '603-RC0805FR-071KL', 7, 1, 0, 0, REQ, 'Primary: R103 only.'),
    ('A  Board parts', 'R301, R302, R304, R306, R401, R402, R404, R406, R501, R502, R504, R506, R701', '10 kΩ 1 % 0805',
     '603-RC0805FR-0710KL', 13, 8, 0, 0, REQ, ''),
    ('A  Board parts', 'R303, R305, R403, R405, R503, R505', '10 Ω 1 % 0805 (gate)', '603-RC0805FR-0710RL', 6, 4, 0, 0, REQ, ''),
    ('A  Board parts', 'R601, R611, R621', '150 Ω 1 % 0805 (sensor attenuator)', '603-RC0805FR-07150RL', 3, 0, 0, 0, REQ, ''),
    ('A  Board parts', 'R801, R803, R804, R806, R807, R809', '2.2 kΩ 1 % 0805 (Hall)', '603-RC0805FR-072K2L', 6, 0, 0, 0, REQ, ''),
    ('A  Board parts', 'U201', '12 V 1 A switching regulator, 9-72 V in, SIP-3', '495-TSR1-48120WI', 1, 1, 0, 0, REQ, ''),
    ('A  Board parts', 'U202', '5 V 1 A switching regulator, SIP-3', '919-R-78E5.0-1.0', 1, 0, 0, 0, REQ,
     'Primary: not fitted. Its 5 V and 3.3 V rails only feed the current sensors, the Hall section and J3.'),
    ('A  Board parts', 'U203', '3.3 V 1 A LDO, SOT-223', '621-AZ1117CH-3.3TRG1', 1, 0, 0, 0, REQ,
     'SUBSTITUTE for TLV1117LV33DCYR (Mouser backorder to Nov 2026). Same SOT-223 pinout (1 GND, 2/tab OUT, 3 IN); '
     '18 V max input; ceramic-stable, C204 10 µF is fine.'),
    ('A  Board parts', 'U301, U401, U501', '100 V half-bridge gate driver, SOIC-8', '595-UCC27282QDRQ1', 3, 2, 0, 0, REQ,
     'SUBSTITUTE for UCC27282DR (backorder to Jan 2027; UCC27282D to 2028). Automotive-grade version of the same part, '
     'same SOIC-8 pinout.'),
    ('A  Board parts', 'U601, U602, U603', '±31 A Hall current sensor, 50 mV/A', '595-TMCS1133B2AQDVGR', 3, 0, 0, 0, REQ,
     'Only 52 in stock at Mouser: order early. Primary: not fitted; bridge pads 1-2 of U601, U602 and U603 with a short '
     '18 AWG copper link, because the sensor sits in the power path.'),
    ('A  Board parts', 'U801', 'Hex Schmitt inverter with Ioff, SOIC-14', '595-SN74LV14ADR', 1, 0, 0, 0, REQ, ''),
    # ---------------------------------------------------------------- DNP tuning parts
    ('B  DNP tuning parts', 'C306, C406, C506', '330 pF 100 V C0G 0805 (snubber, DNP)', '80-C0805C331J1G', 3, 0, 0, 0, OPT,
     'Only if switch-node ringing needs a snubber.'),
    ('B  DNP tuning parts', 'R307, R407, R507', '10 Ω 1206 (snubber, DNP)', '603-RC1206FR-0710RL', 3, 0, 0, 0, OPT, ''),
    ('B  DNP tuning parts', 'D301, D302, D401, D402, D501, D502', '40 V 0.5 A Schottky, SOD-323 (HO/LO clamp, DNP)',
     '755-RB560VM-40FHTE17', 6, 0, 0, 0, OPT,
     'SUBSTITUTE for B0540WS-7-F (obsolete). Mouser lists a 70 % tariff on this part.'),
    # ---------------------------------------------------------------- power harness
    ('C  Power harness', 'Pack lead to secondary J2', 'XT90-S anti-spark female plug', 'C3040691', 0, 0, 1, 1, REQ,
     'LCSC. Its built-in resistor precharges C101/C102. Check the listing photo shows the anti-spark sleeve.'),
    ('C  Power harness', 'Bench-supply lead to primary J2; load lead to secondary J2', 'XT90 female plug', 'C3040685', 0, 0, 2, 1, REQ, 'LCSC.'),
    ('C  Power harness', 'Motor phase lead to J4', 'MR30 male plug', 'C99873', 0, 0, 1, 1, REQ, 'LCSC.'),
    ('C  Power harness', 'Inductor/transformer leads to J5 on both boards', 'XT30 male plug', 'C99101', 0, 0, 2, 0, REQ,
     'LCSC. Minimum order 5.'),
    ('C  Power harness', 'Cable plug for J6', 'XT60 male plug', 'C5334533', 0, 0, 1, 0, OPT,
     'LCSC. Only needed if J6 feeds another board.'),
    ('C  Power harness', 'Pack lead fuse', '10 A MINI blade fuse rated 58 VDC', '576-0997010.WXN', 0, 0, 1, 2, REQ,
     'The board has no fuse between J2 and the bus. A 32 V automotive fuse is not rated for a 42 V pack.'),
    ('C  Power harness', 'Pack lead fuse', 'Inline MINI fuse holder, 16 AWG leads', '576-0FHM0003ZXJU', 0, 0, 1, 0, REQ, ''),
    # ---------------------------------------------------------------- signal cables
    ('D  Signal cables', 'J3 5 V cable: board J3 and LaunchPad J3:21 (+5 V) / J3:22 (GND)', 'JST XH 2-pin housing', '306-XHP-2',
     0, 0, 2, 0, REQ, 'The housing fits the LaunchPad 0.64 mm square pins; mark pin 1 (+5 V) on both ends.'),
    ('D  Signal cables', 'Motor Hall lead to J7', 'JST XH 5-pin housing', '306-XHP-5', 0, 0, 1, 0, REQ,
     'Order: +5 V, A, B, C, GND. Identify +5 V and GND on the motor lead with a meter first.'),
    ('D  Signal cables', 'J3 cable (2 whole leads); Hall lead (3 leads cut in half, soldered to the motor wires)',
     'JST XH pre-crimped lead, contact both ends, 22 AWG, 8 in', '306-ASXHSXH22K203', 0, 0, 5, 0, REQ,
     'Replaces loose contacts and a crimper. Black only: mark the wires. Insulate the Hall solder joints.'),
    ('D  Signal cables', 'J1 ribbon, one per board', '40-pin 2x20 IDC ribbon cable, socket-socket, about 150 mm', '485-1988', 0, 0, 2, 0, REQ,
     'Raspberry Pi GPIO cable: standard keyed 2.54 mm IDC.'),
    ('D  Signal cables', 'Ribbon to LaunchPad: male end into the ribbon socket, female end onto the LaunchPad pin',
     'Male-female jumper wires, 22 AWG silicone, 200 mm, 30 pcs', '485-5837', 0, 0, 1, 0, REQ,
     'About 22 wires: 14 signals + 2 GND for the secondary, 5 signals + 1 GND for the primary. See launchpad_adapter*.csv. '
     'Not in the first Mouser cart: use lab or own stock.'),
    # ---------------------------------------------------------------- magnetics
    ('F  DAB magnetics', 'Transformer (2 halves) + inductor (1 half)', 'ETD29 N87 ferrite core half, ungapped', '871-B66358GX187', 0, 0, 3, 1, REQ,
     'Transformer 1:1, about 10 + 10 turns: 0.13 T peak at 40 V, 100 kHz.'),
    ('F  DAB magnetics', 'Series inductor (paired with 1 ungapped half)', 'ETD29 N87 core half, 0.5 mm gap', '871-B66358G0500X187', 0, 0, 1, 1, REQ,
     'Wind about 9 turns and adjust to 20 µH on an LCR meter. Check the AL value on the TDK datasheet before winding.'),
    ('F  DAB magnetics', 'Transformer + inductor', 'ETD29 bobbin, 13-pin THT', '871-B66359W1013T1', 0, 0, 2, 1, REQ, ''),
    ('F  DAB magnetics', 'Windings', 'Magnet wire kit: 22 AWG 40 ft, 26 AWG 75 ft, 30 AWG 200 ft', '474-PRT-11363', 0, 0, 1, 0, REQ,
     'Use about 5 x 26 AWG in parallel per winding (2.2 A RMS, 100 kHz).'),
    ('F  DAB magnetics', 'Inter-winding insulation, clamping the core halves', 'Polyimide (Kapton) tape, 20 mm x 10 m', '392-108464', 0, 0, 1, 0, REQ,
     'The TDK clips (B66359S2000X000) have a 200-piece minimum, so tape the core halves together.'),
    # ---------------------------------------------------------------- DAB bench
    ('G  DAB bench test', 'Series diode for bench supply B (secondary-side battery stand-in)', '60 V 5 A Schottky, axial',
     '625-SB560A-E3', 0, 0, 1, 0, REQ,
     'Dummy-load run: in series with bench supply B so the DAB cannot push current back into it.'),
    ('G  DAB bench test', 'Resistive load, 3 in parallel = 16.7 Ω, 86 W at 38 V', '50 Ω 100 W vitreous-enamel resistor', '588-L100J50RE', 0, 0, 3, 0, OPT,
     'Skip if the lab has a DC electronic load. About 29 W each; mount clear of anything flammable.'),
    # ---------------------------------------------------------------- mechanical
    ('H  Mechanical', 'Board feet, 4 per board', 'M3 x 10 mm aluminium hex standoff, F-F', '728-FM1307-3005-A', 0, 0, 8, 2, REQ,
     'Not in the first Mouser cart: use lab or own stock (4 M3 holes per board).'),
    ('H  Mechanical', 'Standoff screws', 'M3 x 6 mm pan-head screw, stainless', '608-RM3X6MM2701', 0, 0, 8, 2, REQ,
     'Not in the first Mouser cart: use lab or own stock.'),
    # ---------------------------------------------------------------- owned
    ('I  Already owned', 'Controller for both boards', 'F28P65x LaunchPad', '595-LAUNCHXL-F28P65X', 0, 0, 0, 0, OWNED,
     'Already owned: not ordered or counted. Mouser shows 0 in stock.'),
    # ---------------------------------------------------------------- not needed (decided 24 Sep 2026)
    ('J  Not needed', 'LaunchPad adapter board', 'Pad-per-hole perfboard, 100 x 160 mm', '854-PR3U', 0, 0, 0, 0, DROPPED,
     'No adapter: each ribbon is jumpered straight to the LaunchPad pins (section D, 485-5837).'),
    ('J  Not needed', 'LaunchPad adapter: sockets on J1-J8', '2x10 2.54 mm socket strip (4)', '200-SSW11001TD', 0, 0, 0, 0, DROPPED,
     'No adapter board.'),
    ('J  Not needed', 'LaunchPad adapter: ribbon headers (2)', '40-pin 2.54 mm shrouded header', '710-61204021621', 0, 0, 0, 0, DROPPED,
     'No adapter board. The two board J1 headers stay in section A.'),
    ('J  Not needed', 'LaunchPad adapter: 5 V input', 'JST XH 2-pin top entry', '306-B2BXHALFSNP', 0, 0, 0, 0, DROPPED,
     'The J3 cable plugs straight onto LaunchPad J3:21/J3:22.'),
    ('J  Not needed', 'LaunchPad adapter: PWM and K_XFMR series resistors (11)', '33 Ω 1 % 1/4 W metal film', '603-MFR-25FBF52-33R', 0, 0, 0, 0, DROPPED,
     'Direct jumpers. Add 33 Ω in series with a jumper only if its PWM edge rings.'),
    ('J  Not needed', 'LaunchPad adapter: ADC series resistors (8)', '1.8 kΩ 1 % 1/4 W metal film', '603-MFR-25FBF52-1K8', 0, 0, 0, 0, DROPPED,
     'Direct jumpers. Power the LaunchPad from the secondary J3 so it is never off while a board is powered.'),
    ('J  Not needed', 'LaunchPad adapter: ADC input capacitors (8)', '330 pF 100 V C0G radial', '80-C315C331J1G', 0, 0, 0, 0, DROPPED,
     'Direct jumpers.'),
    ('J  Not needed', 'XH crimp contacts', 'JST SXH-001T-P0.6 contact', '306-SXH-001T-P0.6', 0, 0, 0, 0, DROPPED,
     'Replaced by pre-crimped leads (section D, 306-ASXHSXH22K203).'),
    ('J  Not needed', 'Crimping the XH contacts', 'Micro crimping pliers (Adafruit)', '485-350', 0, 0, 0, 0, DROPPED,
     'Pre-crimped leads need no crimper.'),
    ('J  Not needed', 'Adapter and J3 cable wiring', '22 AWG stranded hook-up wire, 6 x 25 ft', '485-3111', 0, 0, 0, 0, DROPPED,
     'No adapter board to wire.'),
    ('J  Not needed', 'Bench-supply, load and magnetics leads', '14 AWG silicone wire, red + black', '426-FIT0583', 0, 0, 0, 0, DROPPED,
     'Use lab wire.'),
    ('J  Not needed', 'Harness joints', 'Heat-shrink assortment, 280 pcs', '485-4559', 0, 0, 0, 0, DROPPED,
     'Use existing stock; it is still needed on the pack-lead and Hall-lead joints.'),
    ('J  Not needed', 'Bench-supply leads', '4 mm banana plug, red', '392-101676', 0, 0, 0, 0, DROPPED,
     'Cut an existing banana lead set.'),
    ('J  Not needed', 'Bench-supply leads', '4 mm banana plug, black', '392-101675', 0, 0, 0, 0, DROPPED,
     'Cut an existing banana lead set.'),
]


# Original part -> availability elsewhere (Digi-Key detail path, LCSC C number)
ALT = [
    ('UCC27282DR', 'U301, U401, U501', 'Backorder to Jan 2027 (UCC27282D to 2028)',
     '0 in stock; 1,937 due 19 Oct 2026. $1.46 at 10.', 'texas-instruments/UCC27282DR/13213543', '', '',
     'Keep UCC27282QDRQ1 from Mouser: same part, automotive grade, in stock.'),
    ('TLV1117LV33DCYR', 'U203', 'Backorder, due 2 Nov 2026', '0 in stock; 2,500 due 16 Oct 2026. $0.23 at 10.',
     'texas-instruments/TLV1117LV33DCYR/2666508', '', '', 'Keep AZ1117CH-3.3 from Mouser.'),
    ('CL31B106KAHNNNE', '10 µF 1206 (6 places)', 'Backorder to Jan 2027', '0 in stock; no date given.',
     'samsung-electro-mechanics/CL31B106KAHNNNE/3887462', '', '', 'Keep KEMET C1206C106K3RACAUTO from Mouser.'),
    ('RC2512FK-0710KL', 'R101', 'Backorder, due 23 Oct 2026', '0 in stock; 4,000 due 23 Nov 2026.',
     'yageo/RC2512FK-0710KL/5921809', '', '', 'Keep Stackpole RMCF2512FT10K0 from Mouser.'),
    ('G2RL-1-E DC12', 'K701, K702', 'Backorder, due 11 Dec 2026', 'In stock (5,128). $5.70 each, $4.90 at 20. DK# Z2834-ND.',
     'aratas-formerly-omron-components/G2RL-1-E-DC12/368834', '', '',
     'Either works. Mouser G2RL-1-E-CF DC12 is in stock, cheaper ($4.08) and uses the same footprint.'),
    ('AO3400A', 'Q701', 'Not sold (Alpha & Omega)', 'In stock (304,537). $0.52 each, $0.32 at 10.',
     'alpha-omega-semiconductor-inc/AO3400A/1855772', '', '',
     'Either works. FDN337N keeps the order on Mouser; AO3400A is the original.'),
    ('B0540WS-7-F', 'D301-D502 (DNP)', 'Obsolete', 'Diodes original not listed; only clone parts (Slkor, Goodwork).', '', '', '',
     'Keep ROHM RB560VM-40FHTE-17 (DNP tuning part only).'),
    ('Amass XT60PW-M', 'J2 battery input', 'Not sold', 'Not sold. Kaifeng XT60 clones only in cable and vertical-PCB styles.', '',
     'LCSC: 0 in stock. Alternative XT90PW-M.G.Y (right angle, 12,125 in stock, $0.84), mating XT90S-F.G.Y anti-spark on the pack.',
     'C3040689',
     'Use XT90PW-M on J2 (KiCad footprint AMASS_XT90PW-M exists) with an XT90-S anti-spark plug on the pack: this brings back '
     'anti-spark and removes the precharge adapter. XT60PB-M vertical (C19268037, 22,239 in stock) also works.'),
    ('Amass XT90-S (pack lead)', 'Pack anti-spark plug', 'Not sold', 'Not sold (Kaifeng XT90H only, not anti-spark).', '',
     'LCSC XT90S-F.G.Y: 2,810 in stock, $1.07. Listed as the anti-spark female.', 'C3040691',
     'Check the listing photo shows the anti-spark sleeve before ordering.'),
    ('Amass XT60PW-F', 'J6 fused bus out', 'Not sold', 'Not sold.', '', 'LCSC: 3,457 in stock, $0.65.', 'C428722',
     'Only if J6 stays XT60; see the J6 change proposed for your power plan (JST VH 2-pin, on Mouser).'),
    ('Amass XT30PW-F', 'J5 transformer', 'Not sold', 'Not sold (Kaifeng XT30UPB vertical only).', '',
     'LCSC XT30PW-F20.G.Y: 18,898 in stock, $0.33. Mate XT30U-M (C99101, 82,280 in stock).', 'C2913282',
     'Check the pin length and footprint against the Amass drawing (the F20 variant).'),
    ('Amass MR30PW-FB', 'J4 motor', 'Not sold', 'Not sold.', '',
     'LCSC MR30PW-F20.G.Y: 7,597 in stock, $0.47. Mate MR30-M (C99873, 19,846 in stock, $0.36).', 'C19268035',
     'Check the pin length and footprint against KiCad AMASS_MR30PW-FB.'),
    ('Amass XT90H-M / XT60H cable plugs', 'Harness', 'DFRobot XT60/XT90 pairs', 'Kaifeng XT60H/XT90H', '',
     'LCSC XT90H-M.G.Y (C3040683, 7,755 in stock, $0.66); XT60H-M (C5334533), XT60H-F (C30170202).', 'C3040683', ''),
]


# ---------------------------------------------------------------- board placement (read from the routed PCB)
PCB = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'secondary_v3.kicad_pcb'))
BOARD_MM = 100.0
# Parts fitted on the DAB primary (see the Primary build sheet); checked against the Qty primary column.
PRIMARY_REFS = set('C101 C102 C103 C201 C202 C301 C302 C303 C304 C305 C401 C402 C403 C404 C405 F201 J1 J2 J5 '
                   'Q301 Q302 Q401 Q402 R101 R102 R103 R301 R302 R303 R304 R305 R306 R401 R402 R403 R404 R405 R406 '
                   'U201 U301 U401'.split())


def read_pcb():
    """Reference -> (x, y, MPN, value, DNP, silk refdes) for every BOM footprint on the PCB (all on the top side)."""
    parts = {}
    for blk in re.split(r'\n\t\(footprint ', open(PCB).read())[1:]:
        prop = dict(re.findall(r'\(property "([^"]+)" "([^"]*)"', blk))
        attr = ' '.join(re.findall(r'\(attr ([^)]*)\)', blk))
        if 'exclude_from_bom' in attr:
            continue
        x, y = (float(v) for v in re.search(r'\n\t\t\(at ([-\d.]+) ([-\d.]+)', blk).groups())
        side = re.search(r'\(layer "([^"]+)"\)', blk).group(1)
        refblk = re.search(r'\(property "Reference".*?\n\t\t\)', blk, re.S).group(0)
        silk = re.search(r'\(layer "([^"]+)"\)', refblk).group(1) == 'F.SilkS' and ' hide' not in refblk
        assert side == 'F.Cu', f'{prop["Reference"]} is on {side}'
        parts[prop['Reference']] = (x, y, prop.get('MPN', ''), prop['Value'], 'dnp' in attr.split(), silk)
    return parts


def expand(refs):
    """'C202-C204, C301' -> ['C202', 'C203', 'C204', 'C301']"""
    out = []
    for item in refs.split(','):
        item = item.strip()
        m = re.fullmatch(r'([A-Z]+)(\d+)-([A-Z]+)(\d+)', item)
        if m:
            assert m.group(1) == m.group(3), item
            out += [f'{m.group(1)}{n}' for n in range(int(m.group(2)), int(m.group(4)) + 1)]
        else:
            assert re.fullmatch(r'[A-Z]+\d+', item), item
            out.append(item)
    return out


def zone(x, y):
    col = 'left' if x < BOARD_MM / 3 else 'right' if x > 2 * BOARD_MM / 3 else 'centre'
    row = 'top' if y < BOARD_MM / 3 else 'bottom' if y > 2 * BOARD_MM / 3 else 'middle'
    return 'centre' if (row, col) == ('middle', 'centre') else f'{row} {col}'


def where(parts, refs):
    return '; '.join(f'{r} {zone(*parts[r][:2])} ({parts[r][0]:.0f}, {parts[r][1]:.0f})' for r in refs)


def norm(s):
    return re.sub(r'[^A-Z0-9]', '', s.upper())


def check_board_rows(parts):
    """Every BOM footprint is on exactly one section A/B row, with matching count, MPN, DNP and primary count."""
    seen = {}
    for sec, refs, desc, mn, qs, qp, qo, sp, status, notes in LINES:
        if sec[0] not in 'AB':
            continue
        rl = expand(refs)
        for r in rl:
            assert r in parts, f'{r} ({refs}) is not on the PCB'
            assert r not in seen, f'{r} is on two BOM rows'
            seen[r] = mn
            pm = norm(parts[r][2])
            bm = norm(MOUSER[mn][1])
            assert pm and (bm.startswith(pm) or pm.startswith(bm)), f'{r}: PCB MPN {parts[r][2]} vs BOM {MOUSER[mn][1]}'
            assert parts[r][4] == (sec[0] == 'B'), f'{r}: DNP flag does not match section {sec}'
        assert len(rl) == qs, f'{refs}: {len(rl)} refs but Qty secondary {qs}'
        pr = [r for r in rl if r in PRIMARY_REFS]
        assert len(pr) == qp, f'{refs}: {len(pr)} primary refs but Qty primary {qp}'
    missing = sorted(set(parts) - set(seen))
    assert not missing, f'PCB parts with no BOM row: {missing}'
    assert PRIMARY_REFS <= set(seen), sorted(PRIMARY_REFS - set(seen))
    return seen


# Bring-up blocks, in soldering and test order. Each part belongs to exactly one block (checked).
# Bring-up blocks, in soldering and test order. Each block only needs the blocks before it to be tested, and every
# part belongs to exactly one block (checked).
BLOCKS = [
    ('1 Power input', 'R101-R103, C101-C103, U603, R621, R622, C621, J1, J2',
     'U603 is in the power path between J2 and the bus, so it and its output parts go on now. J1 goes on now so '
     'every test from here on is read at the ribbon pins.'),
    ('2 Aux supplies', 'F201, C201-C204, U201-U203, J3', ''),
    ('3 Current sensors', 'U601, U602, C601, C611, R601, R602, R611, R612', ''),
    ('4 Halls', 'J7, F801, R801-R809, C801-C804, U801', ''),
    ('5 Relays', 'Q701, D701, R701, K701, K702', ''),
    ('6A Leg A driver', 'U301, C301, C302, R301-R306, D301, D302', 'Gate drive is checked before the MOSFETs go on.'),
    ('6A Leg A power stage', 'Q301, Q302, C303-C306, R307', ''),
    ('6B Leg B driver', 'U401, C401, C402, R401-R406, D401, D402', ''),
    ('6B Leg B power stage', 'Q401, Q402, C403-C406, R407', ''),
    ('6C Leg C driver', 'U501, C501, C502, R501-R506, D501, D502', 'Secondary only.'),
    ('6C Leg C power stage', 'Q501, Q502, C503-C506, R507', 'Secondary only.'),
    ('7 Output connectors', 'F101, J4, J5, J6', ''),
]
AGREE = ' Agree the bench set-up before powering.'
LEG = ('Powered as block 2 (no bus load). Jumper +3V3 (TP203) to J1 pin {lo} (PWM_{x}L): GL_{x} (TP{n}02) goes to about '
       '12 V; remove the jumper: 0 V. Repeat on J1 pin {hi} (PWM_{x}H): GL_{x} stays at 0 V (GH_{x} cannot be checked '
       'until the MOSFETs are on). Primary: it has no +3V3; take 3.3 V from the LaunchPad, grounds joined through the ribbon.')
# The firmware has no single-leg PWM command yet: agree how the leg is driven before the power-stage test.
STAGE = ('Bench supply at about 20 V with a low current limit, nothing on J4/J5. PWM on leg {x} only from the LaunchPad: '
         'scope GH_{x} (TP{n}01), GL_{x} (TP{n}02) and SW_{x} (TP{n}03). SW_{x} swings 0 V to the bus, dead time about '
         '300 ns, supply current stays low (no shoot-through).')
BLOCK_TEST = {
    '1 Power input': 'Unpowered: DC_BUS (TP101) and BAT_IN (J2 +) to GND read open. Then bench supply into J2, about '
                     '50 mA limit, ramp to 40 V: about 6 mA (4 mA bleeder + 2.2 mA V_BAT divider); V_BAT at J1 pin 16 = V / 17.9 (2.23 V at '
                     '40 V). Switch off: the bus bleeds below 5 V in about 45 s.' + AGREE,
    '2 Aux supplies': 'Unpowered: TP201 (+12 V), TP202 (+5 V), TP203 (+3V3) to GND not shorted. Powered (ramp to 40 V): '
                      '+12 V, +5 V and +3.3 V present; note where +12 V starts (about 17 V in) and the idle supply current. '
                      'I_BAT at J1 pin 18 reads about 1.435 V (U603, no current). Primary: +12 V only.' + AGREE,
    '3 Current sensors': 'Powered, no current: I_LEG_A (J1 pin 20) and I_LEG_B (J1 pin 22) read about 1.435 V.',
    '4 Halls': 'Powered, nothing in J7: HALL_A/B/C (J1 pins 34-36) read about 3.3 V. Short J7 pin 2, 3, then 4 (Hall A, B, C) '
               'to J7 pin 5 (GND) in turn: only the matching pin goes to 0 V. Never short pin 1 (+5 V).',
    '5 Relays': 'Unpowered: SW_A (TP303) rings through to J4 pin 1 and SW_B (TP403) to J4 pin 2 (U601/U602 and the relay '
                'NC contacts). Powered: jumper +3V3 (TP203) to J1 pin 27 (K_XFMR_CMD): both relays click and the supply '
                'current rises; remove the jumper: they release.',
    '6A Leg A driver': LEG.format(x='A', n=3, lo=4, hi=2),
    '6A Leg A power stage': STAGE.format(x='A', n=3) + AGREE,
    '6B Leg B driver': LEG.format(x='B', n=4, lo=8, hi=6),
    '6B Leg B power stage': STAGE.format(x='B', n=4) + AGREE,
    '6C Leg C driver': LEG.format(x='C', n=5, lo=12, hi=10),
    '6C Leg C power stage': STAGE.format(x='C', n=5) + AGREE,
    '7 Output connectors': 'Unpowered: J4 pins 1/2 ring through to SW_A/SW_B (relays at rest) and J4 pin 3 to SW_C; J6 + '
                           'to DC_BUS (TP101) through F101.',
}
# Order within a block: fine-pitch ICs first (room to drag-solder), then small passives, tall through-hole last.
SOLDER_RANK = {
    '595-UCC27282QDRQ1': 1, '595-SN74LV14ADR': 1, '595-TMCS1133B2AQDVGR': 1, '621-AZ1117CH-3.3TRG1': 2,
    '512-FDN337N': 3, '621-1N4148W-F': 3, '755-RB560VM-40FHTE17': 3,
    '603-RC0805FR-071KL': 4, '603-RC0805FR-0710KL': 4, '603-RC0805FR-0710RL': 4, '603-RC0805FR-07150RL': 4,
    '603-RC0805FR-072K2L': 4, '80-C0805C103K5R': 4, '80-C0805C104K5R': 4, '603-CC805JKNPO9BN472': 4,
    '187-CL21B474KAFNNNE': 4, '80-C0805C331J1G': 4,
    '603-RC1206FR-0716K9L': 5, '603-RC1206FR-0710RL': 5, '80-C1206C106K3RAUTO': 5, '810-C3225X7R2A225K': 5,
    '708-RMCF2512FT10K0': 5, '576-0407002.WR': 5, '652-MF-MSMF020-2': 5,
    '306-S2B-XH-ALFSN': 6, '306-S5B-XH-ALFSN': 6, '710-61204021621': 6,
    '595-CSD19534KCS': 7, '495-TSR1-48120WI': 8, '919-R-78E5.0-1.0': 8, '653-G2RL-1ECFDC12': 8,
    '667-EEU-FS1J102': 9, 'C3040689': 10, 'C19268035': 10, 'C2913282': 10, 'C428722': 10,
}
PASSIVE = {m for m, k in SOLDER_RANK.items() if k in (4, 5)}  # chip R, C, fuses: soldered in one first pass
AMASS = 'Check the polarity against the footprint (pad 1 = negative, chamfered housing corner) before soldering.'
WATCH = {
    '667-EEU-FS1J102': 'Polarized. The "+" on the silk is positive; the can stripe (negative) goes on the shaded half of the circle.',
    '621-1N4148W-F': 'Polarized: cathode band to the bar on the silk.',
    '755-RB560VM-40FHTE17': 'DNP: leave empty unless the leg tests call for clamps.',
    '80-C0805C331J1G': 'DNP: leave empty unless the leg tests call for a snubber.',
    '603-RC1206FR-0710RL': 'DNP: leave empty unless the leg tests call for a snubber.',
    '595-UCC27282QDRQ1': 'Pin 1 (dot or bevelled edge) to the silk pin-1 mark.',
    '595-SN74LV14ADR': 'Pin 1 (dot or bevelled edge) to the silk pin-1 mark.',
    '595-TMCS1133B2AQDVGR': 'Pin 1 to the silk dot (by the large pad 1). Pads 1-2 carry the current: high heat, plenty of flux.',
    '621-AZ1117CH-3.3TRG1': 'The large tab is soldered to a big pad: high heat, plenty of flux.',
    '512-FDN337N': 'SOT-23: fits one way round.',
    '595-CSD19534KCS': 'The metal tab goes on the side of the silk outline with the double line.',
    '495-TSR1-48120WI': 'Pin 1 (+Vin) to the silk circle (square pad).',
    '919-R-78E5.0-1.0': 'No pin-1 mark on the silk: pin 1 (+Vin) goes in the square pad. Reversed, it swaps input and output: check against the RECOM pin drawing.',
    '653-G2RL-1ECFDC12': 'Pin grid fits one way. Brush rather than soak when cleaning flux.',
    '710-61204021621': 'Key notch on the side with the small silk rectangle, next to the "1" by pin 1 (square pad).',
    '306-S2B-XH-ALFSN': 'Body on the silk outline, opening toward the board edge.',
    '306-S5B-XH-ALFSN': 'Body on the silk outline, opening toward the board edge.',
    'C3040689': AMASS, 'C2913282': AMASS + ' Short 2 mm tails: check the fillet.', 'C428722': AMASS,
    'C19268035': 'Check pin 1 against the footprint before soldering. Short 2 mm tails: check the fillet.',
}


def block_of():
    out = {}
    for name, refs, _ in BLOCKS:
        for r in expand(refs):
            assert r not in out, f'{r} is in two blocks'
            out[r] = name
    return out


def unit_price(mn, q):
    p = MOUSER[mn][4][0][1]
    for b, u in MOUSER[mn][4]:
        if q >= b:
            p = u
    return p


def order_qty(mn, need):
    """Smallest cost for at least `need`; a larger price break wins if it costs at most SPARE_USD more."""
    if need == 0:
        return 0
    need = max(need, MIN_QTY.get(mn, 1))
    best_q, best_c = need, need * unit_price(mn, need)
    for b, _ in MOUSER[mn][4]:
        if b > need and b * unit_price(mn, b) <= best_c + SPARE_USD + 1e-9:
            best_q, best_c = b, b * unit_price(mn, b)
    return best_q


def dist(mn):
    return 'LCSC' if mn in LCSC else 'Mouser'


def link(mn):
    if mn in LCSC:
        return 'https://www.lcsc.com/product-detail/%s.html' % mn
    return 'https://www.mouser.com/ProductDetail/' + mn


WHERE = 'Where on the board (x, y mm from the top-left corner, J1 header along the top edge)'
HEAD = ['Section', 'Refs / use', WHERE, 'Fit on primary', 'Description', 'Manufacturer', 'MPN', 'Distributor', 'Distributor #', 'Link',
        'Qty secondary', 'Qty primary', 'Qty off-board', 'Spares', 'Order qty', 'Unit price (USD)', 'Ext price (USD)',
        'Tariff %', 'Tariff est. (USD)', f'Stock {SNAPSHOT}', 'Status', 'First Mouser cart', 'Notes / substitution']
NBRK = 4  # price-break columns kept to the right so the unit price updates when the order qty changes


def build():
    os.makedirs(OUT, exist_ok=True)
    parts = read_pcb()
    bag = check_board_rows(parts)
    wb = Workbook()
    ws = wb.active
    ws.title = 'BOM'
    bold = Font(bold=True)
    hdr_fill = PatternFill('solid', fgColor='DDE6F0')
    sec_fill = PatternFill('solid', fgColor='F2F2F2')
    opt_font = Font(color='7F7F7F')

    ws.append(['IOBC Rev N purchasing BOM: secondary board, DAB primary board, harness, cables and magnetics'])
    ws['A1'].font = Font(bold=True, size=13)
    ws.append([f'Mouser and LCSC prices and stock read on {SNAPSHOT}. Edit the Order qty column; unit price follows the '
               'price breaks in the hidden columns. Tariff % is what Mouser displays for US shipping; LCSC duty is not included.'])
    ws.append([])
    ws.append(HEAD + [f'Break {i} qty' for i in range(1, NBRK + 1)] + [f'Break {i} USD' for i in range(1, NBRK + 1)])
    for c in ws[4]:
        c.font = bold
        c.fill = hdr_fill
        c.alignment = Alignment(wrap_text=True, vertical='top')
    first = ws.max_row + 1

    col = {h: get_column_letter(i + 1) for i, h in enumerate(HEAD)}
    bq0 = len(HEAD) + 1
    totals = {'req': 0.0, 'opt': 0.0, 'tar_req': 0.0, 'tar_opt': 0.0, 'sec': 0.0, 'pri': 0.0, 'lcsc': 0.0, 'cart': 0.0}
    cart = []
    upload = {'Mouser': {}, 'LCSC': {}}
    last_sec = None
    for sec, refs, desc, mn, qs, qp, qo, sp, status, notes in LINES:
        if sec != last_sec:
            ws.append([sec])
            ws.cell(ws.max_row, 1).font = bold
            for c in ws[ws.max_row]:
                c.fill = sec_fill
            last_sec = sec
        mfr, mpn, stock, tar, brk = MOUSER[mn]
        need = qs + qp + qo + sp
        oq = order_qty(mn, need) if status not in (OWNED, DROPPED) else 0
        in_cart = ((sec[0] in FIRST_CART and mn not in FIRST_CART_SKIP) or mn in FIRST_CART_PARTS) \
            and dist(mn) == 'Mouser' and oq > 0
        r = ws.max_row + 1
        brk = (brk + [brk[-1]] * NBRK)[:NBRK]
        oc, uc, ec, tc = col['Order qty'], col['Unit price (USD)'], col['Ext price (USD)'], col['Tariff %']
        bq = f'{get_column_letter(bq0)}{r}:{get_column_letter(bq0 + NBRK - 1)}{r}'
        bp = f'{get_column_letter(bq0 + NBRK)}{r}:{get_column_letter(bq0 + 2 * NBRK - 1)}{r}'
        board = sec[0] in 'AB'
        rl = expand(refs) if board else []
        pr = [r for r in rl if r in PRIMARY_REFS]
        row = [sec, refs, where(parts, rl) if board else '',
               (', '.join(pr) if pr else 'None') if board else '', desc, mfr, mpn, dist(mn), mn, link(mn), qs, qp, qo, sp, oq,
               f'=IF({oc}{r}>0,LOOKUP({oc}{r},{bq},{bp}),0)', f'={oc}{r}*{uc}{r}', tar / 100.0, f'={ec}{r}*{tc}{r}',
               stock, status, 'Yes' if in_cart else '', notes] + [b for b, _ in brk] + [u for _, u in brk]
        ws.append(row)
        ws.cell(r, HEAD.index('Link') + 1).hyperlink = link(mn)
        ws.cell(r, HEAD.index('Link') + 1).style = 'Hyperlink'
        ws.cell(r, HEAD.index('Unit price (USD)') + 1).number_format = '$#,##0.000'
        ws.cell(r, HEAD.index('Ext price (USD)') + 1).number_format = '$#,##0.00'
        ws.cell(r, HEAD.index('Tariff est. (USD)') + 1).number_format = '$#,##0.00'
        ws.cell(r, HEAD.index('Tariff %') + 1).number_format = '0%'
        for c in ws[r]:
            c.alignment = Alignment(wrap_text=True, vertical='top')
            if status != REQ:
                c.font = opt_font
        ext = oq * unit_price(mn, oq) if oq else 0.0
        if in_cart:
            totals['cart'] += ext
            cart.append([mn, oq, mpn, sec.split('  ')[1]])
        if status == REQ and dist(mn) == 'LCSC':
            totals['lcsc'] += ext
        if status == REQ:
            totals['req'] += ext
            totals['tar_req'] += ext * tar / 100.0
            totals['sec'] += qs * unit_price(mn, oq or 1)
            totals['pri'] += qp * unit_price(mn, oq or 1)
        elif status == OPT:
            totals['opt'] += ext
            totals['tar_opt'] += ext * tar / 100.0
        if oq:
            u = upload[dist(mn)].setdefault(mn, [0, mpn, set()])
            u[0] += oq
            u[2].add(sec.split('  ')[1])
    last = ws.max_row

    ec, tc, sc, dc = col['Ext price (USD)'], col['Tariff est. (USD)'], col['Status'], col['Distributor']
    ws.append([])
    summary = [
        ('Required parts, subtotal', f'=SUMIF({sc}{first}:{sc}{last},"Required",{ec}{first}:{ec}{last})'),
        ('Required parts, Mouser tariff estimate', f'=SUMIF({sc}{first}:{sc}{last},"Required",{tc}{first}:{tc}{last})'),
        ('Optional parts (DNP tuning, XT60 plug, resistor load), subtotal', f'=SUMIF({sc}{first}:{sc}{last},"Optional",{ec}{first}:{ec}{last})'),
        ('Optional parts, Mouser tariff estimate', f'=SUMIF({sc}{first}:{sc}{last},"Optional",{tc}{first}:{tc}{last})'),
        ('Total, required only, before shipping and tax', f'={ec}{last + 2}+{ec}{last + 3}'),
        ('Total, everything, before shipping and tax', f'={ec}{last + 2}+{ec}{last + 3}+{ec}{last + 4}+{ec}{last + 5}'),
        ('of which LCSC (all rows; add LCSC shipping and duty)', f'=SUMIF({dc}{first}:{dc}{last},"LCSC",{ec}{first}:{ec}{last})'),
        ('First Mouser cart (sections A-D less jumpers, SB560 diode), before tariff and shipping',
         f'=SUMIF({col["First Mouser cart"]}{first}:{col["First Mouser cart"]}{last},"Yes",{ec}{first}:{ec}{last})'),
    ]
    for label, f in summary:
        ws.append([''] * (HEAD.index('Ext price (USD)') - 1) + [label, f])
        r = ws.max_row
        ws.cell(r, HEAD.index('Ext price (USD)')).font = bold
        ws.cell(r, HEAD.index('Ext price (USD)')).alignment = Alignment(horizontal='right')
        ws.cell(r, HEAD.index('Ext price (USD)') + 1).number_format = '$#,##0.00'
        ws.cell(r, HEAD.index('Ext price (USD)') + 1).font = bold

    widths = {'Section': 16, 'Refs / use': 30, WHERE: 44, 'Fit on primary': 22, 'Description': 36, 'Manufacturer': 16, 'MPN': 20, 'Distributor #': 22,
              'Link': 44, 'Notes / substitution': 70}
    for i, h in enumerate(HEAD):
        ws.column_dimensions[get_column_letter(i + 1)].width = widths.get(h, 11)
    for i in range(bq0, bq0 + 2 * NBRK):
        ws.column_dimensions[get_column_letter(i)].hidden = True
    ws.freeze_panes = 'C5'

    # ------------------------------------------------------------ placement sheet (one row per part)
    pl = wb.create_sheet('Placement')
    pl.append(['Board placement: every part on the PCB, from the routed secondary_v3.kicad_pcb. All parts are on the top side.'])
    pl['A1'].font = Font(bold=True, size=13)
    pl.append(['x, y in mm from the top-left corner of the 100 x 100 mm board, top side up with the J1 40-pin header along the top edge and J2 (XT90) and J6 (XT60) off the bottom edge. '
               'x, y is the footprint origin: the part centre for SMD parts, usually pin 1 for through-hole parts. '
               'The bag column is the distributor part number printed on the bag label.'])
    pl.append([])
    pl.append(['Ref', 'Value', 'Bag (distributor #)', 'Description', 'Zone', 'x (mm)', 'y (mm)', 'Refdes on silk',
               'Secondary', 'Primary'])
    for c in pl[4]:
        c.font = bold
        c.fill = hdr_fill
    desc_of = {mn: d for sec, refs, d, mn, *_ in LINES if sec[0] in 'AB'}
    key = lambda r: (int(re.sub(r'\D', '', r)) // 100, re.sub(r'\d', '', r), int(re.sub(r'\D', '', r)))
    for r in sorted(parts, key=key):
        x, y, mpn, val, dnp, silk = parts[r]
        pl.append([r, val, bag[r], desc_of[bag[r]], zone(x, y), round(x, 1), round(y, 1),
                   'Yes' if silk else 'No: F.Fab only (see layers PDF page 6)',
                   'DNP (leave empty)' if dnp else 'Fit', 'Fit' if r in PRIMARY_REFS else 'Leave off'])
        if dnp:
            for c in pl[pl.max_row]:
                c.font = opt_font
    for w, c in zip((8, 18, 24, 50, 16, 8, 8, 34, 16, 10), 'ABCDEFGHIJ'):
        pl.column_dimensions[c].width = w
    pl.freeze_panes = 'B5'
    pl.auto_filter.ref = f'A4:J{pl.max_row}'

    # ------------------------------------------------------------ bag sheets
    blk = block_of()
    missing = sorted(set(parts) - set(blk)) + sorted(set(blk) - set(parts))
    assert not missing, f'parts not in exactly one block / not on the PCB: {missing}'
    assert set(SOLDER_RANK) >= set(bag.values()) and set(WATCH) <= set(bag.values()), 'rank/watch keys'
    mpn_of = {mn: MOUSER[mn][1] for mn in bag.values()}
    bags = {}
    for r, mn in bag.items():
        bags.setdefault(mn, []).append(r)
    order = [b for b, *_ in BLOCKS]
    refkey = lambda r: (re.sub(r'\d', '', r), int(re.sub(r'\D', '', r)))

    bl = wb.create_sheet('Bag labels')
    bl.append(['Bag labels: one row per bag of board parts. Write the "Write on the bag" text on each bag.'])
    bl['A1'].font = Font(bold=True, size=13)
    bl.append(['Quantities are per board. Primary = the DAB primary built from the second PCB. '
               'DNP = do not populate (tuning footprints left empty).'])
    bl.append([])
    bl.append(['Bag (distributor #)', 'MPN', 'What', 'Write on the bag', 'Secondary qty', 'Primary qty', 'Primary refs',
               'Blocks', 'Watch'])
    for c in bl[4]:
        c.font = bold
        c.fill = hdr_fill
    for mn in sorted(bags, key=lambda m: (min(order.index(blk[r]) for r in bags[m]), SOLDER_RANK[m], m)):
        rl = sorted(bags[mn], key=refkey)
        dnp = all(parts[r][4] for r in rl)
        pr = [r for r in rl if r in PRIMARY_REFS]
        bl.append([mn, mpn_of[mn], desc_of[mn], ('DNP: ' if dnp else '') + ', '.join(rl),
                   0 if dnp else len(rl), len(pr), ', '.join(pr) if pr else 'None',
                   'P (passives pass)' if mn in PASSIVE else
                   ', '.join(b.split(' ')[0] for b in order if any(blk[r] == b for r in rl)), WATCH.get(mn, 'Not polarized.')])
        if dnp:
            for c in bl[bl.max_row]:
                c.font = opt_font
    for w, c in zip((22, 22, 40, 50, 10, 10, 30, 12, 60), 'ABCDEFGHI'):
        bl.column_dimensions[c].width = w
    bl.freeze_panes = 'B5'

    sb = wb.create_sheet('Solder by bag', 0)
    sb.append(['Solder by bag, in order: follow the Step numbers. First every passive bag (all its places), then the blocks '
               'in bring-up order; each block is cleaned, inspected and tested before the next. DNP rows: leave empty. '
               'Primary column: what goes on the DAB primary board.'])
    sb['A1'].font = Font(bold=True, size=13)
    sb.append(['Where: zone and x, y in mm from the top-left corner, top side up with the J1 40-pin header along the top edge '
               'and J2/J6 off the bottom edge. x, y is the footprint origin (part centre for SMD, usually pin 1 for '
               'through-hole). Refs marked * have their label on F.Fab only (see fab/secondary_v3_layers.pdf page 6).'])
    sb.append([])
    sb.append(['Block', 'Step', 'Bag (distributor #)', 'MPN', 'What', 'Refs', 'Where', 'Secondary', 'Primary', 'Watch'])
    for c in sb[4]:
        c.font = bold
        c.fill = hdr_fill
    placed = []
    n = 0
    links = {'1 ': ('U603 footprint', 'Wire link pad 1 to pad 2 (18 AWG) instead of U603'),
             '3 ': ('U601, U602 footprints', 'Wire link pad 1 to pad 2 (18 AWG) on each'),
             '5 ': ('K701, K702 footprints', 'Wire link pad 11 to pad 14 on each')}

    def add(mn, rl):
        nonlocal n
        dnp = all(parts[r][4] for r in rl)
        if not dnp:
            n += 1
        pr = [r for r in rl if r in PRIMARY_REFS]
        sb.append(['', '' if dnp else n, mn, mpn_of[mn], desc_of[mn],
                   ', '.join(r + ('' if parts[r][5] else '*') for r in rl),
                   '; '.join(f'{r} {zone(*parts[r][:2])} ({parts[r][0]:.0f}, {parts[r][1]:.0f})' for r in rl),
                   'DNP: leave empty' if dnp else f'Fit {len(rl)}',
                   (f'Fit {len(pr)}: ' + ', '.join(pr)) if pr else 'Leave off', WATCH.get(mn, 'Not polarized.')])
        if dnp:
            for c in sb[sb.max_row]:
                c.font = opt_font
        return rl

    def header(title, note):
        sb.append([title] + ([''] * 8) + [note])
        for c in sb[sb.max_row]:
            c.font = bold
            c.fill = sec_fill

    # Pass 1: every passive bag, all its places at once. None of them changes a block test.
    header('P Passives (all blocks)', 'One bag at a time, every place it goes. 0805 first, then the larger chips. '
           'The ICs go on later with these around them: use a narrow tip and plenty of flux there.')
    for mn in sorted({m for m in bag.values() if m in PASSIVE},
                     key=lambda m: (all(parts[r][4] for r in bags[m]), SOLDER_RANK[m],
                                    min(order.index(blk[r]) for r in bags[m]), m)):
        placed += add(mn, sorted(bags[mn], key=refkey))
    n += 1
    sb.append(['', n, '', '', 'Clean, inspect', '', 'Clean the flux, inspect every joint, check for bridges.', '', '', ''])
    for c in sb[sb.max_row]:
        c.font = bold

    for b, _, note in BLOCKS:
        header(b, note)
        here = sorted({bag[r] for r in parts if blk[r] == b and bag[r] not in PASSIVE},
                      key=lambda m: (all(parts[r][4] for r in bags[m]), SOLDER_RANK[m], m))
        for mn in here:
            placed += add(mn, sorted((r for r in bags[mn] if blk[r] == b), key=refkey))
        if b[:2] in links:
            where_, what = links[b[:2]]
            sb.append(['', '', '', '', 'Primary only', where_, '', 'Not on the secondary', what, ''])
        n += 1
        sb.append(['', n, '', '', 'Clean, inspect, test', '', BLOCK_TEST[b], '', '',
                   'Clean the flux, inspect with magnification, then test. Do not start the next block until this passes.'])
        for c in sb[sb.max_row]:
            c.font = bold
    assert sorted(placed) == sorted(parts), 'Solder by bag does not cover every part exactly once'
    for w, c in zip((18, 6, 22, 22, 36, 30, 60, 16, 26, 60), 'ABCDEFGHIJ'):
        sb.column_dimensions[c].width = w
    for ws_ in (bl, sb):
        for row in ws_.iter_rows(min_row=4):
            for c in row:
                c.alignment = Alignment(wrap_text=True, vertical='top')
    sb.freeze_panes = 'C5'

    # ------------------------------------------------------------ primary build sheet
    pb = wb.create_sheet('Primary build')
    rows = [
        ['DAB primary: second Rev N board, built from the same PCB'],
        [],
        ['Block', 'Fit on the primary', 'Leave off', 'Why'],
        ['Power input', 'J2 (XT90), C101/C102, R101 bleeder, R102/R103/C103 V_BAT divider',
         'F101, J6', 'Fed from the isolated bench supply; V_BAT reads the input voltage.'],
        ['Aux supplies', 'F201, U201, C201, C202 (12 V for the gate drivers)',
         'U202, U203, C203, C204, J3 (the 5 V and 3.3 V rails would feed only the current sensors, the Hall section and J3; '
         'the secondary powers the LaunchPad)',
         'The 12 V supply runs from the primary input: it starts at about 17 V, so the DAB is tested from about 20 V upward. '
         'Below that the gate drivers hold every MOSFET off.'],
        ['Half bridges', 'Legs A and B: U301/U401, Q301/Q302/Q401/Q402, R301-R306, R401-R406, C301-C305, C401-C405',
         'All of leg C: U501, Q501, Q502, R501-R506, C501-C505. DNP parts stay unfitted.', 'A full bridge needs two legs.'],
        ['Current sensing', 'Three wire links: pad 1 to pad 2 on the U601, U602 and U603 footprints (18 AWG copper across '
         'both 4.4 mm pads)', 'U601-U603, R601/R602/C601, R611/R612/C611, R621/R622/C621',
         'Each sensor sits in the power path, so its footprint must be bridged. The secondary U601/U602 measure the same '
         'transformer current in charge mode and trip both bridges; the bench supply shows the primary input current.'],
        ['Mode relays', 'Two wire links: pad 11 to pad 14 on the K701 and K702 footprints (5 mm apart)',
         'K701, K702, Q701, R701, D701, J4',
         'Legs A/B connect permanently to J5. That removes a firmware dependency and any chance of a relay opening under load.'],
        ['Transformer output', 'J5 (XT30)', '', 'Series inductor + transformer primary.'],
        ['Hall', '', 'J7, F801, R801-R809, C801-C804, U801', 'No motor on the primary.'],
        ['Controller', 'J1', '', 'Second ribbon, jumpered to the LaunchPad per launchpad_adapter_primary.csv.'],
        [],
        [f'Primary part count: {len(PRIMARY_REFS)} fitted parts plus 5 wire links '
         f'(secondary: {sum(not v[4] for v in parts.values())}).'],
        [],
        ['Bench set-up notes'],
        ['1', 'Primary J2 <- isolated bench supply A (stands in for the rectified mains; current-limited, at least 3 A). '
              'Keep the primary PWM off until its V_BAT reading (a passive divider, valid even while its electronics are off) '
              'shows about 20 V.'],
        ['2', 'Secondary J2 <- the pack (charging run), or isolated bench supply B through the SB560 diode with the load resistor '
              'across J2 (dummy-load run). Supply B holds the bus like a battery, so the secondary electronics are alive before '
              'the DAB starts. Size the resistor to draw more than the DAB delivers; the diode stops the DAB back-feeding supply B.'],
        ['3', 'The LaunchPad takes 5 V from the secondary J3 only.'],
        ['4', 'Both boards share ground through the LaunchPad, so both bench supplies must be isolated (floating).'],
        ['5', 'The primary ribbon is jumpered to the LaunchPad per launchpad_adapter_primary.csv (ePWM1/2, V_BAT on CMPSS4). '
              'See secondary/docs/interface-control.md.'],
    ]
    for r in rows:
        pb.append(r)
    pb['A1'].font = Font(bold=True, size=13)
    for c in pb[3]:
        c.font = bold
        c.fill = hdr_fill
    pb['A15'].font = bold
    for w, c in zip((18, 60, 50, 70), 'ABCD'):
        pb.column_dimensions[c].width = w
    for row in pb.iter_rows(min_row=3):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical='top')

    # ------------------------------------------------------------ notes
    nt = wb.create_sheet('Notes')
    notes = [
        ['Schematic status'],
        ['Done on 23 Sep 2026: J2 XT90PW-M; J4/J5 LCSC F20 variants; MPN-only substitutions K701/K702 G2RL-1-E-CF DC12, Q701 FDN337N, '
         'U203 AZ1117CH-3.3TRG1, U301/U401/U501 UCC27282QDRQ1, R101 RMCF2512FT10K0, 10 µF C1206C106K3RACAUTO, '
         '4.7 nF CC0805JKNPO9BN472, D301-D502 RB560VM-40FHTE-17.'],
        ['Open: check the F20 pin lengths of J4/J5 against the Amass drawings before layout.'],
        [],
        ['Not bought from Mouser or LCSC'],
        ['PCB fabrication (JLCPCB, two boards). LCSC parts can often ship with the JLCPCB order.'],
        ['Lab equipment: isolated bench supply (40 V, at least 3 A) plus a second isolated supply (about 38 V, 3 A) as the '
         'secondary battery stand-in; oscilloscope and probes; LCR meter for the magnetics; DMMs.'],
        ['Already owned: F28P65x LaunchPad, 10S battery pack and charger, scooter hub motor.'],
        [],
        ['Assumptions to check'],
        ['The XT90S-F listing should show the anti-spark sleeve.'],
        ['Tariff % is what Mouser showed on the product page; parts with no tariff note are counted as 0 %.'],
        ['Stock is a snapshot. TMCS1133B2AQDVGR (52), TSR 1-48120WI (29), UCC27282QDRQ1 (75), 0997010.WXN (10) and '
         'ASXHSXH22K203 (243) are low.'],
    ]
    for r in notes:
        nt.append(r)
    for r in (1, 5, 10):
        nt.cell(r, 1).font = bold
    nt.column_dimensions['A'].width = 140
    for row in nt.iter_rows():
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical='top')

    # ------------------------------------------------------------ other sources for substituted parts
    al = wb.create_sheet('Other sources')
    al.append([f'Original parts that Mouser lacked: Digi-Key and LCSC availability on {SNAPSHOT}'])
    al['A1'].font = Font(bold=True, size=13)
    al.append([])
    al.append(['Original part', 'Used for', 'Mouser', 'Digi-Key', 'Digi-Key link', 'Elsewhere', 'Link', 'Recommendation'])
    for c in al[3]:
        c.font = bold
        c.fill = hdr_fill
    dk = 'https://www.digikey.com/en/products/detail/'
    lc = 'https://www.lcsc.com/product-detail/'
    for row in ALT:
        orig, use, mouser, dks, dkl, other, otl, rec = row
        al.append([orig, use, mouser, dks, dk + dkl if dkl else '', other, lc + otl + '.html' if otl else '', rec])
        r = al.max_row
        for ci, v in ((5, dkl), (7, otl)):
            if v:
                al.cell(r, ci).hyperlink = al.cell(r, ci).value
                al.cell(r, ci).style = 'Hyperlink'
    for w, c in zip((20, 18, 26, 34, 40, 40, 40, 60), 'ABCDEFGH'):
        al.column_dimensions[c].width = w
    for row in al.iter_rows(min_row=3):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical='top')
    al.append([])
    al.append(['LCSC ships from China: add shipping and any US import duty at checkout. LCSC can combine shipping with a '
               'JLCPCB board order placed at the same time (check the option at checkout).'])

    # ------------------------------------------------------------ upload sheets + CSVs
    nrows = 0
    for d, fname in (('Mouser', 'mouser_upload.csv'), ('LCSC', 'lcsc_upload.csv')):
        up = wb.create_sheet(d + ' upload')
        up.append([d + ' #', 'Quantity', 'Manufacturer part #', 'Customer part # (used in)'])
        for c in up[1]:
            c.font = bold
        rows = [[mn, q, mpn, ' + '.join(sorted(s))] for mn, (q, mpn, s) in upload[d].items()]
        nrows += len(rows)
        for r in rows:
            up.append(r)
        for w, c in zip((24, 10, 24, 40), 'ABCD'):
            up.column_dimensions[c].width = w
        with open(os.path.join(OUT, fname), 'w', newline='') as f:
            w = csv.writer(f)
            w.writerow([d + ' Part Number', 'Quantity', 'Manufacturer Part Number', 'Customer Part Number'])
            w.writerows(rows)
    with open(os.path.join(OUT, 'mouser_first_cart.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['Mouser Part Number', 'Quantity', 'Manufacturer Part Number', 'Customer Part Number'])
        w.writerows(cart)
    rows = range(nrows)

    path = os.path.join(OUT, 'IOBC_RevN_BOM_Mouser.xlsx')
    wb.save(path)
    return path, totals, len(rows)


# ---------------------------------------------------------------- DAB primary: separate solder-by-bag workbook
# Block refs include the passives so they sort by block in the passives pass; only the other parts are listed per block.
PRIMARY_BLOCKS = [
    ('1 Power input', 'R101-R103, C101-C103, J1, J2',
     [('U603 footprint', 'Wire link: pad 1 to pad 2 (the two large 4.4 mm pads), 18 AWG copper. It carries the input '
       'current, so solder it like the TMCS1133 current pads: high heat, plenty of flux.')],
     'Unpowered: DC_BUS (TP101) to GND reads open; J2 + to DC_BUS reads about 0 Ω (through the U603 link). Then isolated '
     'bench supply into J2, about 50 mA limit, ramp to 40 V: about 6 mA (4 mA bleeder + 2.2 mA V_BAT divider); V_BAT at '
     'J1 pin 16 = V / 17.9 (2.23 V at 40 V). Switch off: the bus bleeds below 5 V in about 45 s.'),
    ('2 12 V supply', 'F201, C201, C202, U201', [],
     'Unpowered: TP201 (+12 V) to GND not shorted. Powered (ramp to 40 V): +12 V present; note where it starts (about '
     '17 V in) and the idle supply current. The primary has no +5 V or +3.3 V: TP202/TP203 stay dead.'),
    ('3 Wire links', '',
     [('U601, U602 footprints', 'Wire link on each: pad 1 to pad 2 (the two large pads), 18 AWG copper, high heat.'),
      ('K701, K702 footprints', 'Wire link on each: pad 11 to pad 14 (5 mm apart; silk "PRIMARY: LINK 11-14"). Either '
       '11 pad to either 14 pad.')],
     'Unpowered: SW_A (TP303) rings through to J5 pad 1 and SW_B (TP403) to J5 pad 2 (about 0 Ω). Neither reads short '
     'to GND or to DC_BUS (TP101).'),
    ('4A Leg A driver', 'U301, C301, C302, R301-R306', [], None),
    ('4A Leg A power stage', 'Q301, Q302, C303-C305', [], None),
    ('4B Leg B driver', 'U401, C401, C402, R401-R406', [], None),
    ('4B Leg B power stage', 'Q401, Q402, C403-C405', [], None),
    ('5 Transformer connector', 'J5', [],
     'Unpowered: J5 pin 1 rings through to SW_A (TP303) and pin 2 to SW_B (TP403).'),
]
def primary_leg(text):
    return (text.replace('Jumper +3V3 (TP203)', 'Jumper the LaunchPad 3.3 V pin (grounds joined through the ribbon)')
            .replace(' Primary: it has no +3V3; take 3.3 V from the LaunchPad, grounds joined through the ribbon.', ''))


PRIMARY_LEG_TEST = {
    '4A Leg A driver': primary_leg(LEG.format(x='A', n=3, lo=4, hi=2)),
    '4A Leg A power stage': STAGE.format(x='A', n=3).replace('nothing on J4/J5', 'nothing on J5'),
    '4B Leg B driver': primary_leg(LEG.format(x='B', n=4, lo=8, hi=6)),
    '4B Leg B power stage': STAGE.format(x='B', n=4).replace('nothing on J4/J5', 'nothing on J5'),
}


def build_primary():
    parts = read_pcb()
    bag = check_board_rows(parts)
    desc_of = {mn: d for sec, refs, d, mn, *_ in LINES if sec[0] in 'AB'}
    refkey = lambda r: (re.sub(r'\d', '', r), int(re.sub(r'\D', '', r)))
    blk = {}
    for name, refs, _, _ in PRIMARY_BLOCKS:
        for r in (expand(refs) if refs else []):
            assert r not in blk, r
            blk[r] = name
    assert set(blk) == PRIMARY_REFS, sorted(set(blk) ^ PRIMARY_REFS)
    bags = {}
    for r in PRIMARY_REFS:
        bags.setdefault(bag[r], []).append(r)
    order = [b for b, *_ in PRIMARY_BLOCKS]

    wb = Workbook()
    sb = wb.active
    sb.title = 'Solder by bag'
    bold = Font(bold=True)
    hdr_fill = PatternFill('solid', fgColor='DDE6F0')
    sec_fill = PatternFill('solid', fgColor='F2F2F2')
    sb.append(['DAB primary board: solder by bag, in order. Follow the Step numbers: every passive bag first (all its '
               'primary places), then the blocks; each block is cleaned, inspected and tested before the next.'])
    sb['A1'].font = Font(bold=True, size=13)
    sb.append([f'{len(PRIMARY_REFS)} parts plus 5 wire links, on the same Rev N PCB as the secondary. Everything not listed '
               'stays empty, including all DNP footprints. Where: zone and x, y in mm from the top-left corner, top side up '
               'with the J1 40-pin header along the top edge and J2 off the bottom edge (footprint origin: part centre for '
               'SMD, usually pin 1 for through-hole). Powered tests use the isolated bench supply A; agree the set-up first.'])
    sb.append([])
    sb.append(['Block', 'Step', 'Bag (distributor #)', 'MPN', 'What', 'Refs', 'Where', 'Fit', 'Watch'])
    for c in sb[4]:
        c.font = bold
        c.fill = hdr_fill
    n = 0
    placed = []

    def header(title):
        sb.append([title] + [''] * 8)
        for c in sb[sb.max_row]:
            c.font = bold
            c.fill = sec_fill

    def add(mn, rl):
        nonlocal n
        n += 1
        sb.append(['', n, mn, MOUSER[mn][1], desc_of[mn], ', '.join(r + ('' if parts[r][5] else '*') for r in rl),
                   '; '.join(f'{r} {zone(*parts[r][:2])} ({parts[r][0]:.0f}, {parts[r][1]:.0f})' for r in rl),
                   len(rl), WATCH.get(mn, 'Not polarized.')])
        return rl

    def test(text):
        nonlocal n
        n += 1
        sb.append(['', n, '', '', 'Clean, inspect, test' if text else 'Clean, inspect', '',
                   text or 'Clean the flux, inspect every joint, check for bridges.', '',
                   'Do not start the next block until this passes.' if text else ''])
        for c in sb[sb.max_row]:
            c.font = bold

    header('P Passives (all blocks)')
    for mn in sorted((m for m in bags if m in PASSIVE),
                     key=lambda m: (SOLDER_RANK[m], min(order.index(blk[r]) for r in bags[m]), m)):
        placed += add(mn, sorted(bags[mn], key=refkey))
    test(None)
    for name, refs, links, text in PRIMARY_BLOCKS:
        header(name)
        for where_, what in links:  # links first: the U603 link must be on before J2
            n += 1
            sb.append(['', n, '', '', 'Wire link', where_, what, '', 'Bare 18 AWG copper, flat on both pads.'])
        for mn in sorted({bag[r] for r in blk if blk[r] == name and bag[r] not in PASSIVE},
                         key=lambda m: (SOLDER_RANK[m], m)):
            placed += add(mn, sorted((r for r in bags[mn] if blk[r] == name), key=refkey))
        test(text or PRIMARY_LEG_TEST[name] + AGREE * name.endswith('power stage'))
    assert sorted(placed) == sorted(PRIMARY_REFS), 'primary sheet does not cover every primary part exactly once'
    for w, c in zip((24, 6, 22, 22, 36, 26, 60, 6, 60), 'ABCDEFGHI'):
        sb.column_dimensions[c].width = w
    for row in sb.iter_rows(min_row=4):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical='top')
    sb.freeze_panes = 'C5'

    bl = wb.create_sheet('Bags')
    bl.append(['Bags used on the primary'])
    bl['A1'].font = Font(bold=True, size=13)
    bl.append([])
    bl.append(['Bag (distributor #)', 'MPN', 'What', 'Primary refs', 'Qty'])
    for c in bl[3]:
        c.font = bold
        c.fill = hdr_fill
    for mn in sorted(bags, key=lambda m: (SOLDER_RANK[m], m)):
        rl = sorted(bags[mn], key=refkey)
        bl.append([mn, MOUSER[mn][1], desc_of[mn], ', '.join(rl), len(rl)])
    bl.append(['Wire links', '18 AWG bare copper', 'U601, U602, U603 pads 1-2; K701, K702 pads 11-14', '', 5])
    for w, c in zip((22, 22, 44, 50, 6), 'ABCDE'):
        bl.column_dimensions[c].width = w

    path = os.path.join(OUT, 'IOBC_RevN_primary_solder_by_bag.xlsx')
    wb.save(path)
    return path


if __name__ == '__main__':
    p, t, n = build()
    print(p)
    print(f"{n} purchase lines; LCSC required ${t['lcsc']:.2f}")
    print(f"required ${t['req']:.2f} + tariff ${t['tar_req']:.2f}; optional ${t['opt']:.2f} + tariff ${t['tar_opt']:.2f}")
    print(f"per-board parts: secondary ${t['sec']:.2f}, primary ${t['pri']:.2f}")
    print(f"first Mouser cart: ${t['cart']:.2f} before tariff and shipping")
    print(build_primary())
