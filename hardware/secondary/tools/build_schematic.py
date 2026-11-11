"""Generate the Rev N secondary board schematic (hardware/secondary_v3).

Run from this directory:  python3 build_schematic.py
The script writes the .kicad_sch sheets and the IOBC_V3 symbol library one
level up. After the first generation the schematic may be edited in KiCad;
re-running this script overwrites those edits.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from kisch import Library, Project, Sheet, DIRS, snap  # noqa: E402
import symbols  # noqa: E402

OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
DATE = '2026-09-23'
REV = 'N'

# ------------------------------------------------------------------ parts
# key: lib_id, footprint, MPN, datasheet, description
FP = {
    'R0805': 'Resistor_SMD:R_0805_2012Metric_Pad1.20x1.40mm_HandSolder',
    'R1206': 'Resistor_SMD:R_1206_3216Metric_Pad1.30x1.75mm_HandSolder',
    'R2512': 'Resistor_SMD:R_2512_6332Metric_Pad1.40x3.35mm_HandSolder',
    'C0805': 'Capacitor_SMD:C_0805_2012Metric_Pad1.18x1.45mm_HandSolder',
    'C1206': 'Capacitor_SMD:C_1206_3216Metric_Pad1.33x1.80mm_HandSolder',
    'C1210': 'Capacitor_SMD:C_1210_3225Metric_Pad1.33x2.70mm_HandSolder',
    'TP': 'TestPoint:TestPoint_Pad_D1.5mm',
}

PARTS = {
    # resistors (Yageo RC series, 1 %)
    'R10': ('Device:R', FP['R0805'], 'RC0805FR-0710RL', '10 Ω 0805'),
    'R150': ('Device:R', FP['R0805'], 'RC0805FR-07150RL', '150 Ω 0805 1 %'),
    'R1k': ('Device:R', FP['R0805'], 'RC0805FR-071KL', '1 kΩ 0805 1 %'),
    'R2k2': ('Device:R', FP['R0805'], 'RC0805FR-072K2L', '2.2 kΩ 0805'),
    'R10k': ('Device:R', FP['R0805'], 'RC0805FR-0710KL', '10 kΩ 0805'),
    'R16k9': ('Device:R', FP['R1206'], 'RC1206FR-0716K9L', '16.9 kΩ 1206 1 %, 0.1 W at 42 V'),
    'R10k_2512': ('Device:R', FP['R2512'], 'RMCF2512FT10K0', '10 kΩ 2512 1 W bleeder'),
    'R10_1206': ('Device:R', FP['R1206'], 'RC1206FR-0710RL', '10 Ω 1206 snubber (DNP)'),
    # capacitors
    'C100n': ('Device:C', FP['C0805'], 'C0805C104K5RACTU', '100 nF 50 V X7R 0805'),
    'C10n': ('Device:C', FP['C0805'], 'C0805C103K5RACTU', '10 nF 50 V X7R 0805'),
    'C4n7': ('Device:C', FP['C0805'], 'CC0805JKNPO9BN472', '4.7 nF 50 V C0G 0805'),
    'C330p': ('Device:C', FP['C0805'], 'C0805C331J1GACTU', '330 pF 100 V C0G 0805 snubber (DNP)'),
    'C470n': ('Device:C', FP['C0805'], 'CL21B474KAFNNNE', '470 nF 25 V X7R 0805'),
    'C10u': ('Device:C', FP['C1206'], 'C1206C106K3RACAUTO', '10 µF 25 V X7R 1206'),
    'C2u2_100V': ('Device:C', FP['C1210'], 'C3225X7R2A225K230AB', '2.2 µF 100 V X7R 1210'),
    'C1000u': ('Device:C_Polarized', 'Capacitor_THT:CP_Radial_D16.0mm_P7.50mm', 'EEU-FS1J102',
               '1000 µF 63 V low-ESR electrolytic, 2.99 A ripple at 100 kHz'),
    # semiconductors
    'CSD19534KCS': ('Transistor_FET:Q_NMOS_GDS', 'IOBC_V3:TI_KCS0003B_TO220_Vertical',
                    'CSD19534KCS', '100 V 13.7 mΩ NexFET, Qg 17 nC, TO-220'),
    'FDN337N': ('Transistor_FET:AO3400A', 'Package_TO_SOT_SMD:SOT-23', 'FDN337N',
                '30 V N-MOSFET, SOT-23 (SuperSOT-3), G-S-D pinout as AO3400A'),
    '1N4148W': ('Device:D', 'Diode_SMD:D_SOD-123', '1N4148W-7-F', '75 V 150 mA diode, SOD-123'),
    'RB560VM': ('Device:D_Schottky', 'Diode_SMD:D_SOD-323_HandSoldering', 'RB560VM-40FHTE-17',
                '40 V 0.5 A Schottky, SOD-323 (DNP clamp)'),
    'UCC27282D': ('IOBC_V3:UCC27282D', 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', 'UCC27282QDRQ1', 'Automotive grade of UCC27282DR, same die and pinout'),
    'TMCS1133B2A': ('IOBC_V3:TMCS1133', 'IOBC_V3:TI_DVG0010A', 'TMCS1133B2AQDVGR',
                    '±31 A, 50 mV/A, 1.65 V zero at 3.3 V'),
    'SN74LV14A': ('74xx:74LV14', 'Package_SO:SOIC-14_3.9x8.7mm_P1.27mm', 'SN74LV14ADR',
                  'Hex Schmitt inverter, 5.5 V tolerant inputs, Ioff'),
    'TSR': ('IOBC_V3:TSR_1-48120WI', 'IOBC_V3:TRACO_TSR1WI_Vertical', 'TSR 1-48120WI', ''),
    'R78E5': ('IOBC_V3:R-78E5.0-1.0', 'IOBC_V3:RECOM_R78E_1A', 'R-78E5.0-1.0', ''),
    'AZ1117': ('Regulator_Linear:LD1117S33TR_SOT223', 'Package_TO_SOT_SMD:SOT-223-3_TabPin2',
                    'AZ1117CH-3.3TRG1', '3.3 V 1 A LDO, 18 V max input, ceramic-stable'),
    'G2RL': ('Relay:G2RL-1-E', 'Relay_THT:Relay_SPDT_Omron_G2RL-1-E', 'G2RL-1-E-CF DC12',
             'SPDT 16 A relay, 12 V coil 33.3 mA'),
    'FUSE2A': ('Device:Fuse', 'Fuse:Fuse_1206_3216Metric_Pad1.42x1.75mm_HandSolder', '0407002.WR',
               '2 A slow-blow 1206, 63 VDC, 50 A breaking'),
    'PTC200': ('Device:Polyfuse', 'Fuse:Fuse_1812_4532Metric_Pad1.30x3.40mm_HandSolder', 'MF-MSMF020-2',
               '0.2 A hold PTC, 1812'),
    'TP': ('Connector:TestPoint', FP['TP'], '', 'Bare copper test pad'),
}


def add(sheet, key, ref, at, value=None, r=0, dnp=False, **kw):
    lib_id, fp, mpn, desc = PARTS[key]
    if value is None:
        value = mpn or key
    return sheet.place(lib_id, ref, value, at, r=r, footprint=fp, mpn=mpn, description=desc, dnp=dnp, **kw)


def two_pin(sheet, key, ref, at, top, bottom, value=None, r=0, dnp=False, stub=2.54, **kw):
    """Vertical (r=0) or horizontal (r=90, pin 1 left) two-terminal part with nets on both ends."""
    if r == 0:
        kw.setdefault('ref_pos', (at[0] + 2.54, at[1] - 1.27))
        kw.setdefault('val_pos', (at[0] + 2.54, at[1] + 1.27))
    else:
        kw.setdefault('ref_pos', (at[0] - 2.54, at[1] - 2.54))
        kw.setdefault('val_pos', (at[0] - 2.54, at[1] + 3.81))
    p = add(sheet, key, ref, at, value=value, r=r, dnp=dnp, **kw)
    if top:
        sheet.conn(p, 1, top, stub)
    if bottom:
        sheet.conn(p, 2, bottom, stub)
    return p


def route(sheet, start, net, path):
    """Draw wire segments from start following [(direction, length), ...] and end in a net."""
    x, y = start
    pts = [(x, y)]
    d = None
    for d, n in path:
        dx, dy = DIRS[d]
        x, y = x + dx * n, y + dy * n
        pts.append((x, y))
    sheet.wire(*pts)
    if net in ('GND', '+12V', '+5V', '+3V3'):
        sheet.power(net, x, y, d)
    elif net:
        sheet.label(net, x, y, d)
    return (snap(x), snap(y))


def tp(sheet, ref, at, net):
    p = add(sheet, 'TP', ref, at, value=net, ref_pos=(at[0] + 1.27, at[1] - 3.81),
            val_pos=(at[0] + 1.27, at[1] - 6.35), hide_value=True, in_bom=False)
    sheet.conn(p, 1, net, 2.54)
    return p


def notes(sheet, x, y, title, lines, size=1.27):
    sheet.text(title, x, y, size=1.8, bold=True)
    sheet.text('\n'.join(lines), x, y + 3.81, size=size)


# ------------------------------------------------------------------ sheets

def rail(sh, parts, y, net_side, x_start=None):
    """Join pin `net_side` (1 = top, 2 = bottom) of each part to a horizontal rail at y."""
    xs = []
    for p in parts:
        pin = p.pin(net_side)
        sh.wire(pin.pt, (pin.x, y))
        xs.append(pin.x)
    if x_start is not None:
        xs.append(x_start)
    xs = sorted(set(xs))
    for a, b in zip(xs, xs[1:]):
        sh.wire((a, y), (b, y))
    return xs


def half_bridges(sh):
    notes(sh, 18, 17, 'THREE HALF-BRIDGE LEGS', [
        'Legs A and B drive the motor and, through K701/K702, the transformer (DAB, 100 kHz). Leg C drives motor phase C only (20 kHz).',
        'Deadtime is set in the C2000 ePWM (start at 500 ns). The UCC27282 interlock turns both outputs off if HI and LI are both high; it adds no deadtime.',
        'The UCC27282 inputs have 250 kΩ internal pull-downs; the 10 kΩ pull-downs keep the legs off with the ribbon unplugged or the controller in reset.',
    ])
    for i, leg in enumerate('ABC'):
        ox, oy = 18, 40 + i * 76
        base = 300 + i * 100
        sw, hb, ho, lo, gh, gl = 'SW_' + leg, 'HB_' + leg, 'HO_' + leg, 'LO_' + leg, 'GH_' + leg, 'GL_' + leg
        pwm_h, pwm_l = 'PWM_%sH' % leg, 'PWM_%sL' % leg
        sh.text('LEG %s' % leg, ox, oy, size=2, bold=True)
        if leg == 'C':
            sh.text('motor phase C only', ox, oy + 4, size=1.27)
        else:
            sh.text('motor phase %s or transformer' % leg, ox, oy + 4, size=1.27)

        # controller inputs and pull-downs
        two_pin(sh, 'R10k', 'R%d' % (base + 1), (ox + 30, oy + 50), pwm_h, 'GND', value='10k')
        two_pin(sh, 'R10k', 'R%d' % (base + 2), (ox + 42, oy + 50), pwm_l, 'GND', value='10k')
        sh.text('input pull-downs', ox + 27, oy + 62, size=1)

        # driver
        u = add(sh, 'UCC27282D', 'U%d' % (base + 1), (ox + 80, oy + 32), value='UCC27282D',
                ref_pos=(ox + 70.5, oy + 22.5), val_pos=(ox + 70.5, oy + 42.5))
        sh.conn(u, 5, pwm_h, 7.62)
        sh.conn(u, 6, pwm_l, 7.62)
        sh.conn(u, 1, '+12V')
        sh.conn(u, 7, 'GND')
        sh.conn(u, 2, hb, 7.62)
        sh.conn(u, 3, ho, 7.62)
        sh.conn(u, 4, sw, 7.62)
        sh.conn(u, 8, lo, 7.62)
        two_pin(sh, 'C10u', 'C%d' % (base + 1), (ox + 62, oy + 14), '+12V', 'GND', value='10µF 25V')
        sh.text('VDD bypass', ox + 64.5, oy + 17.5, size=1)
        two_pin(sh, 'C470n', 'C%d' % (base + 2), (ox + 118, oy + 14), hb, sw, value='470nF 25V')
        sh.text('bootstrap', ox + 120.5, oy + 17.5, size=1)

        # optional driver-output clamps (DNP)
        d1 = add(sh, 'RB560VM', 'D%d' % (base + 1), (ox + 108, oy + 54), dnp=True, value='RB560VM-40 DNP',
                 ref_pos=(ox + 104.5, oy + 50.5), val_pos=(ox + 104.5, oy + 58.5))
        sh.conn(d1, 1, ho, 5.08)
        sh.conn(d1, 2, sw, 5.08)
        d2 = add(sh, 'RB560VM', 'D%d' % (base + 2), (ox + 108, oy + 64), dnp=True, value='RB560VM-40 DNP',
                 ref_pos=(ox + 104.5, oy + 60.5), val_pos=(ox + 104.5, oy + 68.5))
        sh.conn(d2, 1, lo, 5.08)
        route(sh, d2.pin(2).pt, 'GND', [(0, 5.08), (270, 2.54)])
        sh.text('Output clamps (DNP): fit only if HO-HS or LO-VSS\nrings below -1 V (limit -2 V for <100 ns)', ox + 96, oy + 72, size=1)

        # power stage
        qx, qy1, qy2 = ox + 190, oy + 18, oy + 44
        qh = add(sh, 'CSD19534KCS', 'Q%d' % (base + 1), (qx, qy1), value='CSD19534KCS',
                 ref_pos=(qx + 5.08, qy1 - 1.27), val_pos=(qx + 5.08, qy1 + 1.27))
        ql = add(sh, 'CSD19534KCS', 'Q%d' % (base + 2), (qx, qy2), value='CSD19534KCS',
                 ref_pos=(qx + 5.08, qy2 - 1.27), val_pos=(qx + 5.08, qy2 + 1.27))
        for q_, g, rg_ref, rgs_ref, drv, low_net in ((qh, gh, base + 3, base + 4, ho, sw),
                                                    (ql, gl, base + 5, base + 6, lo, 'GND')):
            gp = q_.pin(1)
            j = (gp.x - 7.62, gp.y)
            rg = add(sh, 'R10', 'R%d' % rg_ref, (gp.x - 17.78, gp.y), r=90, value='10R',
                     ref_pos=(gp.x - 20.32, gp.y - 2.54), val_pos=(gp.x - 20.32, gp.y + 2.54))
            sh.wire(rg.pin(2).pt, j, gp.pt)
            sh.conn(rg, 1, drv, 5.08)
            rgs = add(sh, 'R10k', 'R%d' % rgs_ref, (j[0], j[1] + 7.62), value='10k',
                      ref_pos=(j[0] + 2.54, j[1] + 6.35), val_pos=(j[0] + 2.54, j[1] + 8.89))
            sh.wire(j, rgs.pin(1).pt)
            sh.conn(rgs, 2, low_net)
            sh.label(g, j[0] + 1.27, j[1], 0)
        # switch node
        s_h, d_l = qh.pin(3).pt, ql.pin(2).pt
        node = (s_h[0], snap((s_h[1] + d_l[1]) / 2))
        sh.wire(s_h, node, d_l)
        sh.wire(node, (node[0] + 10.16, node[1]))
        sh.label(sw, node[0] + 10.16, node[1], 0)
        # DC bus and ground rails with local ceramics
        y_bus, y_gnd = qy1 - 11.43, qy2 + 11.43
        caps = []
        for k in range(3):
            cx = qx + 28 + k * 15
            cy = (y_bus + y_gnd) / 2
            caps.append(add(sh, 'C2u2_100V', 'C%d' % (base + 3 + k), (cx, cy), value='2.2µF 100V',
                            ref_pos=(cx + 1.8, cy - 1.27), val_pos=(cx + 1.8, cy + 1.27)))
        d_h, s_l = qh.pin(2), ql.pin(3)
        sh.wire(d_h.pt, (d_h.x, y_bus))
        sh.wire(s_l.pt, (s_l.x, y_gnd))
        rail(sh, caps, y_bus, 1, x_start=d_h.x)
        rail(sh, caps, y_gnd, 2, x_start=s_l.x)
        sh.label('DC_BUS', d_h.x + 1.27, y_bus, 0)
        sh.power('GND', s_l.x, y_gnd, 270)
        sh.text('bus ceramics: place under the FET pair', qx + 26, y_gnd + 2, size=1)
        # snubber (DNP) and test pads
        sx = qx + 88
        rs = add(sh, 'R10_1206', 'R%d' % (base + 7), (sx, oy + 26), dnp=True, value='10R DNP',
                 ref_pos=(sx + 2.54, oy + 24.73), val_pos=(sx + 2.54, oy + 27.27))
        cs = add(sh, 'C330p', 'C%d' % (base + 6), (sx, oy + 38), dnp=True, value='330pF DNP',
                 ref_pos=(sx + 2.54, oy + 36.73), val_pos=(sx + 2.54, oy + 39.27))
        sh.conn(rs, 1, sw)
        sh.wire(rs.pin(2).pt, cs.pin(1).pt)
        sh.conn(cs, 2, 'GND')
        sh.text('switch-node RC snubber,\ntune after measurement', sx - 4, oy + 50, size=1)
        for k, net in enumerate((gh, gl, sw)):
            tp(sh, 'TP%d' % (base + 1 + k), (sx + 25 + k * 12, oy + 30), net)
        sh.text('test pads', sx + 23, oy + 20, size=1)


def power_bus(sh):
    notes(sh, 15, 17, 'BATTERY INPUT AND DC BUS', [
        'Battery: 10S Li-ion, 36 V nominal, 30-42 V (charger JY-420150, 42 V / 1.5 A). Bench supply only for bring-up.',
        'J2 is XT90 male (the board is the load). The pack lead carries the main fuse and an XT90-S anti-spark female;',
        'its resistor precharges C101/C102. Never make or break J2 with the bridges running.',
        'U603 on the Current sensing sheet measures battery current between BAT_IN and DC_BUS.',
    ])
    j2 = sh.place('Connector_Generic:Conn_01x02', 'J2', 'XT90PW-M', (22, 62.23), mirror=True,
                  footprint='Connector_AMASS:AMASS_XT90PW-M_1x02_P10.90mm_Horizontal', mpn='XT90PW-M.G.Y',
                  description='Battery input; pad 1 negative, pad 2 positive per footprint marking',
                  ref_pos=(18, 57), val_pos=(14, 69))
    route(sh, j2.pin(2).pt, 'BAT_IN', [(0, 7.62)])
    route(sh, j2.pin(1).pt, 'GND', [(0, 5.08), (270, 5.08)])
    sh.text('pad 2 = +\npad 1 = -', 15, 74, size=1)

    y_bus, y_gnd = 50, 86
    cy = (y_bus + y_gnd) / 2
    c101 = add(sh, 'C1000u', 'C101', (72, cy), value='1000µF 63V', ref_pos=(74.5, cy - 1.27), val_pos=(74.5, cy + 1.27))
    c102 = add(sh, 'C1000u', 'C102', (92, cy), value='1000µF 63V', ref_pos=(94.5, cy - 1.27), val_pos=(94.5, cy + 1.27))
    r101 = add(sh, 'R10k_2512', 'R101', (112, cy), value='10k 1W', ref_pos=(114.5, cy - 1.27), val_pos=(114.5, cy + 1.27))
    r102 = add(sh, 'R16k9', 'R102', (132, 59), value='16.9k 1%', ref_pos=(134.5, 57.73), val_pos=(134.5, 60.27))
    r103 = add(sh, 'R1k', 'R103', (132, 77), value='1k 1%', ref_pos=(134.5, 75.73), val_pos=(134.5, 78.27))
    c103 = add(sh, 'C10n', 'C103', (146, 77), value='10nF', ref_pos=(148.5, 75.73), val_pos=(148.5, 78.27))
    x0 = 58
    rail(sh, [c101, c102, r101, r102], y_bus, 1, x_start=x0)
    rail(sh, [c101, c102, r101, r103, c103], y_gnd, 2)
    sh.label('DC_BUS', x0, y_bus, 180)
    sh.power('GND', c101.pin(2).x, y_gnd, 270)
    mid = (r102.pin(2).x, snap((r102.pin(2).y + r103.pin(1).y) / 2))
    sh.wire(r102.pin(2).pt, mid, r103.pin(1).pt)
    corner = (c103.pin(1).x, mid[1])
    sh.wire(mid, corner, c103.pin(1).pt)
    sh.wire(corner, (corner[0] + 10.16, corner[1]))
    sh.label('V_BAT', corner[0] + 10.16, corner[1], 0)
    sh.text('bulk capacitors', 76, 93, size=1)
    sh.text('bleeder', 108, 93, size=1)
    sh.text('bus voltage sense', 128, 93, size=1)
    tp(sh, 'TP101', (45, 42), 'DC_BUS')
    tp(sh, 'TP102', (64, 100), 'GND')

    # fused bus output
    f101 = add(sh, 'FUSE2A', 'F101', (205, 55), r=90, value='2A slow',
               ref_pos=(201, 51), val_pos=(201, 60.5))
    sh.conn(f101, 1, 'DC_BUS', 5.08)
    sh.conn(f101, 2, 'BUS_OUT', 7.62)
    j6 = sh.place('Connector_Generic:Conn_01x02', 'J6', 'XT60PW-F', (250, 55.88),
                  footprint='Connector_AMASS:AMASS_XT60PW-F_1x02_P7.20mm_Horizontal', mpn='XT60PW-F',
                  description='Fused bus output; pad 1 negative, pad 2 positive per footprint marking',
                  ref_pos=(252.5, 53), val_pos=(252.5, 60.5))
    sh.conn(j6, 2, 'BUS_OUT', 10.16)
    sh.conn(j6, 1, 'GND', 5.08)
    notes(sh, 185, 70, 'Fused bus output (J6)', [
        'Raw battery bus for another board\'s auxiliary supply',
        '(team primary). XT60 female: the board is the source, so',
        'a battery lead cannot be plugged into J6 by mistake.',
        'F101 breaks 50 A at 63 V; a hard short on the J6 wiring',
        'relies on the pack BMS and main fuse.',
    ], size=1.1)

    notes(sh, 15, 112, 'Sizing for the 30-42 V bus', [
        'C101/C102: 2 x 1000 µF = 2.0 mF nominal, 1.6 mF at -20 %. Ripple rating about 4.7 A RMS at 20 kHz (2 x 2.99 A x 0.98 x 0.8',
        'sharing reserve) against a 2.7 A screen (3 A RMS bridge current with 1.3 A DC). Meets the TI motor-drive screen of 1.5 mF',
        'effective (5 A, 20 kHz, 0.5 V ripple). Returned energy: 1.6 mF absorbs 0.59 J from 42 V to 50 V; hardware trips must act first.',
        'R101: 0.18 W at 42 V. After disconnection the bus falls from 42 V to 5 V in about 43 s. Measure before touching.',
        'V_BAT = V_BUS / 17.9 (2.35 V at 42 V; 3.0 V ADC full scale = 53.7 V). R102 || R103 with C103: tau = 9.4 µs.',
    ], size=1.1)
    for k in range(4):
        sh.place('Mechanical:MountingHole', 'H%d' % (k + 1), 'M3', (195 + k * 12, 145),
                 footprint='MountingHole:MountingHole_3.2mm_M3', description='M3 mounting hole, no net', in_bom=False,
                 ref_pos=(193 + k * 12, 141), val_pos=(193 + k * 12, 149.5))
    sh.text('Mounting holes: add more near J2/J4/J5 in layout', 188, 153, size=1)


def aux_supplies(sh):
    notes(sh, 15, 17, 'AUXILIARY SUPPLIES  (all generated from the battery bus)', [
        'U201 starts at about 17 V. Below the UCC27282 5 V UVLO the gate drivers hold every FET off.',
        'The controller (LaunchPad now, controlCARD carrier later) is powered from J3, so the board runs from the battery alone.',
    ])
    y = 50
    f201 = add(sh, 'FUSE2A', 'F201', (25, y), r=90, value='2A slow', ref_pos=(21, y - 4), val_pos=(21, y + 5.5))
    sh.conn(f201, 1, 'DC_BUS', 5.08)
    fp2 = f201.pin(2)
    c201 = add(sh, 'C2u2_100V', 'C201', (40, y + 10), value='2.2µF 100V', ref_pos=(42.5, y + 8.73), val_pos=(42.5, y + 11.27))
    u201 = add(sh, 'TSR', 'U201', (65, y + 2.54), value='TSR 1-48120WI', ref_pos=(57.5, y - 5), val_pos=(57.5, y + 10))
    vin, vout = u201.pin(1), u201.pin(3)
    j = (c201.pin(1).x, fp2.y)
    sh.wire(fp2.pt, j, vin.pt)
    sh.wire(c201.pin(1).pt, j)
    sh.conn(c201, 2, 'GND')
    sh.label('AUX_IN', fp2.x + 1.27, fp2.y, 0)
    sh.wire(j, (j[0], j[1] - 5.08))
    sh.flag(j[0], j[1] - 5.08, 90)
    sh.conn(u201, 2, 'GND')
    sh.nc(u201, 4)
    sh.nc(u201, 5)

    def stage(cap_ref, cap_x, src_pin, dst_pin, net, value='10µF 25V'):
        c = add(sh, 'C10u', cap_ref, (cap_x, y + 10), value=value, ref_pos=(cap_x + 2.5, y + 8.73), val_pos=(cap_x + 2.5, y + 11.27))
        jj = (c.pin(1).x, src_pin.y)
        sh.wire(src_pin.pt, jj)
        if dst_pin is not None:
            sh.wire(jj, dst_pin.pt)
        sh.wire(c.pin(1).pt, jj)
        sh.wire(jj, (jj[0], jj[1] - 5.08))
        sh.power(net, jj[0], jj[1] - 5.08, 90)
        sh.conn(c, 2, 'GND')
        return c

    u202 = add(sh, 'R78E5', 'U202', (112, y + 2.54), value='R-78E5.0-1.0', ref_pos=(104.5, y - 5), val_pos=(104.5, y + 10))
    stage('C202', 88, vout, u202.pin(1), '+12V')
    sh.conn(u202, 2, 'GND')
    u203 = add(sh, 'AZ1117', 'U203', (158, y), value='AZ1117CH-3.3', ref_pos=(153, y - 5), val_pos=(153, y + 10))
    stage('C203', 136, u202.pin(3), u203.pin(3), '+5V')
    sh.conn(u203, 1, 'GND')
    stage('C204', 180, u203.pin(2), None, '+3V3')

    j3 = sh.place('Connector_Generic:Conn_01x02', 'J3', 'S2B-XH-A', (240, 52.54),
                  footprint='Connector_JST:JST_XH_S2B-XH-A_1x02_P2.50mm_Horizontal', mpn='S2B-XH-A',
                  description='5 V controller supply output, JST XH', ref_pos=(242.5, 50), val_pos=(242.5, 57))
    sh.conn(j3, 1, '+5V', 7.62)
    route(sh, j3.pin(2).pt, 'GND', [(180, 5.08), (270, 5.08)])
    sh.text('J3: 5 V to the controller\npin 1 = +5 V, pin 2 = GND', 226, 70, size=1)
    sh.flag(20, 80, 90)
    sh.power('GND', 20, 80, 270)
    sh.text('GND power flag', 23, 76, size=1)
    for k, net in enumerate(('+12V', '+5V', '+3V3')):
        tp(sh, 'TP%d' % (201 + k), (90 + k * 14, 88), net)
    sh.text('rail test pads', 88, 78, size=1)
    notes(sh, 15, 104, 'Supply budget and checks', [
        '+12 V (U201, 1 A): drivers about 10 mA at 20 kHz / 60 mA at 100 kHz in total, relay coils 67 mA in charge mode, U202 input',
        '  about 0.3 A at full 5 V load: about 0.45 A worst case. TRACO maximum load capacitance on 12 V: 660 µF.',
        '+5 V (U202, 1 A, 220 µF maximum load capacitance): controller 0.5 A allocation, Hall sensors 40 mA, U203.',
        '+3V3 (U203, 18 V maximum input): three current sensors, SN74LV14A, Hall pull-ups: about 40 mA, 0.07 W.',
        'F201 protects the U201 branch only. TRACO recommends 1.6 A slow-blow; 2 A is used to share one part with F101.',
        'Signals to the controller pass through series resistance, so an unpowered controller pin sees < 2 mA during power-up.',
    ], size=1.1)


def current_sensing(sh):
    notes(sh, 15, 17, 'CURRENT SENSING  (TMCS1133B2A, isolated Hall-effect, ±31 A)', [
        'Signal at the ribbon: V = 1.4348 V + I x 0.043478 V/A (50 mV/A, 1.65 V zero, 150 Ω / 1 kΩ attenuator).',
        'The attenuator keeps the full ±31 A range below the LaunchPad 3.0 V ADC reference (2.87 V at +31 A).',
        'The OC comparator and ALERT output are unused: OC and ALERT to GND, VOC to VS, as the datasheet pin table requires.',
        'Overcurrent trips come from the C2000 CMPSS on these signals. Positive I_BAT = discharge, negative = charging.',
    ], size=1.1)
    chans = [('U601', 'SW_A', 'PHASE_A', 'I_LEG_A', 'Phase A: leg A to K701'),
             ('U602', 'SW_B', 'PHASE_B', 'I_LEG_B', 'Phase B: leg B to K702'),
             ('U603', 'BAT_IN', 'DC_BUS', 'I_BAT', 'Battery: J2 to DC bus')]
    for k, (uref, inp, inn, out, title) in enumerate(chans):
        ox, oy = 15 + k * 92, 48
        base = 601 + k * 10
        sh.text(title, ox, oy, size=1.4, bold=True)
        u = add(sh, 'TMCS1133B2A', uref, (ox + 26, oy + 30), value='TMCS1133B2A',
                ref_pos=(ox + 16.5, oy + 21), val_pos=(ox + 16.5, oy + 39.5))
        sh.conn(u, 1, inp)
        sh.conn(u, 2, inn)
        sh.nc(u, 5)
        sh.conn(u, 3, 'GND')
        vs1, vs2 = u.pin(9), u.pin(10)
        top = vs1.y - 2.54
        sh.wire(vs1.pt, (vs1.x, top), (vs2.x, top), vs2.pt)
        sh.power('+3V3', vs1.x, top, 90)
        c = add(sh, 'C100n', 'C%d' % base, (ox + 42, oy + 13), value='100nF',
                ref_pos=(ox + 44.5, oy + 11.73), val_pos=(ox + 44.5, oy + 14.27))
        sh.conn(c, 1, '+3V3')
        sh.conn(c, 2, 'GND')
        sh.text('at VS pins', ox + 44.5, oy + 17, size=1)
        sh.conn(u, 8, '+3V3', 5.08)
        oc, al = u.pin(7), u.pin(4)
        sh.wire(oc.pt, (oc.x + 2.54, oc.y), (al.x + 2.54, al.y), al.pt)
        sh.wire((al.x + 2.54, al.y), (al.x + 2.54, al.y + 2.54))
        sh.power('GND', al.x + 2.54, al.y + 2.54, 270)
        vo = u.pin(6)
        rs = add(sh, 'R150', 'R%d' % base, (vo.x + 21.59, vo.y), r=90, value='150R',
                 ref_pos=(vo.x + 20.32, vo.y - 2.54), val_pos=(vo.x + 20.32, vo.y + 3.81))
        sh.wire(vo.pt, rs.pin(1).pt)
        n = rs.pin(2)
        rp = add(sh, 'R1k', 'R%d' % (base + 1), (n.x + 3.81, n.y + 7.62), value='1k',
                 ref_pos=(n.x + 6.35, n.y + 6.35), val_pos=(n.x + 6.35, n.y + 8.89))
        sh.wire(n.pt, (rp.pin(1).x, n.y), rp.pin(1).pt)
        sh.wire((rp.pin(1).x, n.y), (rp.pin(1).x + 5.08, n.y))
        sh.label(out, rp.pin(1).x + 5.08, n.y, 0)
        sh.conn(rp, 2, 'GND')


def mode_relays(sh):
    notes(sh, 15, 17, 'MODE RELAYS AND POWER OUTPUTS', [
        'K_XFMR_CMD low, or ribbon unplugged (R701): MOTOR mode. Legs A/B reach motor A/B through the NC contacts.',
        'K_XFMR_CMD high: CHARGE mode. Legs A/B reach the transformer (J5) through the NO contacts. Leg C stays on phase C with its PWM off.',
        'Transfer only with both bridges off, the motor stopped and currents settled. Wait for contact travel and bounce before restarting.',
        'With A/B disconnected, phase C alone has no return path in a three-wire motor. Losing +12 V returns the relays to MOTOR mode.',
    ], size=1.1)
    for k, (leg, kref) in enumerate((('A', 'K701'), ('B', 'K702'))):
        x, y = 40 + k * 60, 62
        kk = add(sh, 'G2RL', kref, (x, y), value='G2RL-1-E-CF DC12', ref_pos=(x + 11.5, y - 1.27), val_pos=(x + 11.5, y + 1.27))
        sh.conn(kk, 'A1', '+12V')
        sh.conn(kk, 'A2', 'COIL_N', 5.08)
        sh.conn(kk, '11', 'PHASE_' + leg, 5.08)
        sh.conn(kk, '12', 'MOTOR_' + leg, 7.62)
        sh.conn(kk, '14', 'XFMR_' + leg, 7.62)
        sh.text('11 common, 12 NC (motor), 14 NO (transformer)', x - 10, y + 27, size=1)
    q = add(sh, 'FDN337N', 'Q701', (60, 110), value='FDN337N', ref_pos=(64, 108.73), val_pos=(64, 111.27))
    sh.conn(q, 3, 'COIL_N', 5.08)
    sh.conn(q, 2, 'GND')
    g = q.pin(1)
    node = (g.x - 7.62, g.y)
    sh.wire(g.pt, node, (node[0] - 10.16, node[1]))
    sh.label('K_XFMR_CMD', node[0] - 10.16, node[1], 180)
    r = add(sh, 'R10k', 'R701', (node[0], node[1] + 7.62), value='10k',
            ref_pos=(node[0] + 2.54, node[1] + 6.35), val_pos=(node[0] + 2.54, node[1] + 8.89))
    sh.wire(node, r.pin(1).pt)
    sh.conn(r, 2, 'GND')
    d = add(sh, '1N4148W', 'D701', (95, 108), r=270, value='1N4148W', ref_pos=(97.5, 106.73), val_pos=(97.5, 109.27))
    sh.conn(d, 1, '+12V')
    sh.conn(d, 2, 'COIL_N', 5.08)
    sh.text('coil driver: both coils in parallel', 38, 130, size=1)
    sh.text('coil flyback', 97.5, 113, size=1)

    j4 = sh.place('Connector_Generic:Conn_01x03', 'J4', 'MR30PW-FB', (230, 60),
                  footprint='Connector_AMASS:AMASS_MR30PW-FB_1x03_P3.50mm_Horizontal', mpn='MR30PW-F20.G.Y',
                  description='Motor phases A/B/C, Amass MR30 female', ref_pos=(232.5, 57), val_pos=(232.5, 68))
    for pin, net in ((1, 'MOTOR_A'), (2, 'MOTOR_B'), (3, 'SW_C')):
        sh.conn(j4, pin, net, 10.16)
    sh.text('J4  MOTOR', 208, 52, size=1.4, bold=True)
    j5 = sh.place('Connector_Generic:Conn_01x02', 'J5', 'XT30PW-F', (230, 90),
                  footprint='Connector_AMASS:AMASS_XT30PW-F_1x02_P2.50mm_Horizontal', mpn='XT30PW-F20.G.Y',
                  description='Transformer winding (DAB), Amass XT30 female', ref_pos=(232.5, 87), val_pos=(232.5, 95))
    sh.conn(j5, 1, 'XFMR_A', 10.16)
    sh.conn(j5, 2, 'XFMR_B', 10.16)
    sh.text('J5  TRANSFORMER', 208, 82, size=1.4, bold=True)
    notes(sh, 160, 110, 'Connector families (no two power ports mate)', [
        'J2 battery in: XT90 male.   J6 bus out: XT60 female.',
        'J4 motor: MR30 3-pin.       J5 transformer: XT30.',
        'J7 Halls, J3 5 V: JST XH.   J1: keyed 2x20 box header.',
        'MR30 carries about 15 A continuous: enough for the 5 A',
        'demonstration; revisit before full-power scooter use.',
    ], size=1.1)


def hall(sh):
    notes(sh, 15, 17, 'HALL SENSOR INTERFACE', [
        'Open-collector Hall sensors, supplied from +5 V through F801. Per channel: 2.2 kΩ pull-up to +3V3, 1 kΩ / 4.7 nF filter (4.7 µs),',
        'two Schmitt inverters in series (non-inverting overall), then 2.2 kΩ in series with the ribbon line.',
        'SN74LV14A inputs tolerate 7 V; Ioff keeps the outputs high-impedance when U801 is unpowered. The output resistors limit current',
        'into an unpowered controller pin to 1.5 mA. A 100 pF phase-to-Hall cable coupling from a 42 V edge adds about 0.9 V at the filter.',
    ], size=1.1)
    j7 = sh.place('Connector_Generic:Conn_01x05', 'J7', 'S5B-XH-A', (20, 55), mirror=True,
                  footprint='Connector_JST:JST_XH_S5B-XH-A_1x05_P2.50mm_Horizontal', mpn='S5B-XH-A',
                  description='Hall sensors: 1 +5V, 2 A, 3 B, 4 C, 5 GND', ref_pos=(16, 51), val_pos=(13, 70))
    sh.conn(j7, 1, 'HALL_5V', 7.62)
    for k, ch in enumerate('ABC'):
        sh.conn(j7, 2 + k, 'HALL_%s_IN' % ch, 7.62)
    route(sh, j7.pin(5).pt, 'GND', [(0, 5.08), (270, 5.08)])
    sh.text('1 +5V  2 A  3 B\n4 C  5 GND', 15, 75, size=1)
    f = add(sh, 'PTC200', 'F801', (70, 50), r=90, value='0.2A PTC', ref_pos=(66, 46), val_pos=(66, 55.5))
    sh.conn(f, 1, '+5V', 5.08)
    sh.conn(f, 2, 'HALL_5V', 5.08)
    sh.text('Hall supply', 64, 58, size=1)
    chan_units = {'A': (1, 2), 'B': (3, 4), 'C': (5, 6)}
    for k, ch in enumerate('ABC'):
        y = 82 + k * 25
        x0 = 30
        sh.label('HALL_%s_IN' % ch, x0, y, 180)
        node1 = (x0 + 7.62, y)
        sh.wire((x0, y), node1)
        rpu = add(sh, 'R2k2', 'R%d' % (801 + 3 * k), (node1[0], y - 7.62), value='2.2k',
                  ref_pos=(node1[0] + 2.54, y - 8.89), val_pos=(node1[0] + 2.54, y - 6.35))
        sh.wire(node1, rpu.pin(2).pt)
        sh.conn(rpu, 1, '+3V3')
        rs = add(sh, 'R1k', 'R%d' % (802 + 3 * k), (node1[0] + 12.7, y), r=90, value='1k',
                 ref_pos=(node1[0] + 11.43, y - 2.54), val_pos=(node1[0] + 11.43, y + 3.81))
        sh.wire(node1, rs.pin(1).pt)
        node2 = (rs.pin(2).x + 5.08, y)
        sh.wire(rs.pin(2).pt, node2)
        c = add(sh, 'C4n7', 'C%d' % (801 + k), (node2[0], y + 7.62), value='4.7nF C0G',
                ref_pos=(node2[0] + 2.54, y + 6.35), val_pos=(node2[0] + 2.54, y + 8.89))
        sh.wire(node2, c.pin(1).pt)
        sh.conn(c, 2, 'GND')
        ua, ub = chan_units[ch]
        g1 = add(sh, 'SN74LV14A', 'U801', (node2[0] + 20.32, y), unit=ua, value='SN74LV14A',
                 ref_pos=(node2[0] + 17.78, y - 5.08), val_pos=(node2[0] + 17.78, y + 5.08), hide_value=True)
        g2 = add(sh, 'SN74LV14A', 'U801', (node2[0] + 43.18, y), unit=ub, value='SN74LV14A',
                 ref_pos=(node2[0] + 40.64, y - 5.08), val_pos=(node2[0] + 40.64, y + 5.08), hide_value=True)
        in1, out1 = {1: (1, 2), 3: (5, 6), 5: (11, 10)}[ua]
        in2, out2 = {2: (3, 4), 4: (9, 8), 6: (13, 12)}[ub]
        sh.wire(node2, g1.pin(in1).pt)
        sh.wire(g1.pin(out1).pt, g2.pin(in2).pt)
        o = g2.pin(out2)
        ro = add(sh, 'R2k2', 'R%d' % (803 + 3 * k), (o.x + 8.89, y), r=90, value='2.2k',
                 ref_pos=(o.x + 7.62, y - 2.54), val_pos=(o.x + 7.62, y + 3.81))
        sh.wire(o.pt, ro.pin(1).pt)
        sh.wire(ro.pin(2).pt, (ro.pin(2).x + 5.08, y))
        sh.label('HALL_%s' % ch, ro.pin(2).x + 5.08, y, 0)
    pu = add(sh, 'SN74LV14A', 'U801', (225, 60), unit=7, value='SN74LV14A', ref_pos=(228, 56), val_pos=(228, 64))
    sh.conn(pu, 14, '+3V3')
    sh.conn(pu, 7, 'GND')
    two_pin(sh, 'C100n', 'C804', (245, 60), '+3V3', 'GND', value='100nF')
    sh.text('U801 supply; C804 at pin 14', 218, 80, size=1)


def controller_interface(sh):
    notes(sh, 15, 17, 'CONTROLLER INTERFACE  (40-pin ribbon)', [
        'Team ICD pin map (Rev M) is kept, except pin 37: SEC_FAULT_N is removed with the sensor OC path and pin 37 is unconnected here.',
        'A host pull-up on pin 37 simply reads "no fault". 14 signals, 16 grounds, 10 unused. No power on the ribbon.',
        'Host side (LaunchPad adapter or controlCARD carrier): 33 Ω at each PWM source and pin 27; 330 pF to GND then 1.8 kΩ at each ADC.',
        'LaunchPad: short individual leads or a passive breakout (launchpad_adapter.csv). Never plug the ribbon pin-for-pin into the LaunchPad.',
    ], size=1.1)
    j1 = sh.place('Connector_Generic:Conn_02x20_Odd_Even', 'J1', '61204021621', (90, 70),
                  footprint='IOBC_V3:Wurth_61204021621', mpn='61204021621',
                  description='2x20 2.54 mm shrouded box header, keyed', ref_pos=(87.5, 43), val_pos=(84, 98))
    nets = {2: 'PWM_AH', 4: 'PWM_AL', 6: 'PWM_BH', 8: 'PWM_BL', 10: 'PWM_CH', 12: 'PWM_CL', 16: 'V_BAT',
            18: 'I_BAT', 20: 'I_LEG_A', 22: 'I_LEG_B', 27: 'K_XFMR_CMD', 34: 'HALL_A', 35: 'HALL_B', 36: 'HALL_C'}
    gnd_bus = [1, 3, 5, 7, 9, 11, 13, 15, 17, 19, 21, 23, 25]
    for pin in range(1, 41):
        if pin in nets:
            sh.conn(j1, pin, nets[pin], 7.62)
        elif pin in gnd_bus:
            p = j1.pin(pin)
            sh.wire(p.pt, (p.x - 2.54, p.y))
        elif pin in (29, 33, 38):
            sh.conn(j1, pin, 'GND', 2.54)
        else:
            sh.nc(j1, pin)
    top, bot = j1.pin(1), j1.pin(25)
    for a, b in zip(gnd_bus, gnd_bus[1:]):
        pa, pb = j1.pin(a), j1.pin(b)
        sh.wire((pa.x - 2.54, pa.y), (pb.x - 2.54, pb.y))
    sh.wire((bot.x - 2.54, bot.y), (bot.x - 5.08, bot.y))
    sh.power('GND', bot.x - 5.08, bot.y, 180)
    notes(sh, 160, 45, 'Pin functions', [
        '2 / 4      PWM_AH / PWM_AL     leg A high / low',
        '6 / 8      PWM_BH / PWM_BL     leg B high / low',
        '10 / 12    PWM_CH / PWM_CL     leg C high / low',
        '16         V_BAT               bus voltage / 17.9',
        '18         I_BAT               battery current',
        '20 / 22    I_LEG_A / I_LEG_B   phase currents',
        '27         K_XFMR_CMD          0 motor, 1 charge',
        '34 - 36    HALL_A / B / C      push-pull via 2.2 kΩ',
        'GND        1-25 odd, 29, 33, 38',
        'NC         14 24 26 28 30 31 32 37 39 40',
    ], size=1.1)


def root(sh, sheets):
    notes(sh, 15, 17, 'IOBC SECONDARY BOARD  Rev N', [
        'Three-leg motor inverter that is also one full bridge of an SPS dual-active-bridge charger. A second board can serve as the primary.',
        'Battery: 10S Li-ion, 30-42 V. Motor: three-wire hub motor with Hall sensors, coast stop, up to 5 A. DAB: legs A/B at 100 kHz.',
        'Controller: F28P65x LaunchPad over the 40-pin ribbon (later a controlCARD carrier). Protection trips: C2000 CMPSS and ePWM trip zones.',
        'As a primary: fit legs A/B and K701/K702 and drive K_XFMR_CMD high. Leg C, J4 and the Hall section may be left unfitted.',
    ], size=1.1)
    for k, s in enumerate(sheets):
        s.box = (15 + (k % 4) * 68, 50 + (k // 4) * 45, 58, 25)
        sh.text(s.box_text, s.box[0] + 2, s.box[1] + 3, size=1)
    notes(sh, 15, 142, 'Rev N changes from Rev M', [
        'Bus is 30-42 V: the 53.5 V charger figure came from the wrong charger. CSD19534KCS FETs: lower Qg, Qoss and Qrr for 100 kHz.',
        'Two 1000 µF bulk capacitors instead of three; 10 kΩ bleeder. XT60 / MR30 / XT30 / JST-XH connectors. SMD fuses.',
        'Sensor OC path removed (U18, VOC dividers, SEC_FAULT_N); overcurrent handled by CMPSS. Ribbon pin 37 now unconnected.',
        'Hall: one SN74LV14A (Ioff) with 2.2 kΩ series outputs; 4.7 nF filter replaces the clamp diodes.',
        'Removed: driver-output clamps (footprints kept, DNP), relay-supply capacitors, U201 input electrolytic, V_BAT output resistor.',
    ], size=1.1)


BOX_TEXT = {
    'Power input and bus': 'J2 battery (XT60)\nC101/C102 bulk, R101 bleeder\nV_BAT divider\nF101 / J6 fused bus out',
    'Auxiliary supplies': 'U201 12 V (TRACO)\nU202 5 V (RECOM)\nU203 3.3 V LDO\nJ3 5 V to controller',
    'Half bridges': 'Legs A, B, C\nUCC27282 + 2 x CSD19534KCS\nlocal bus ceramics\nDNP snubbers and clamps',
    'Current sensing': 'U601 phase A\nU602 phase B\nU603 battery\nTMCS1133B2A',
    'Mode relays and outputs': 'K701/K702 SPDT\nQ701 coil driver\nJ4 motor (MR30)\nJ5 transformer (XT30)',
    'Hall interface': 'J7 Hall connector\nRC filters\nU801 SN74LV14A',
    'Controller interface': 'J1 2x20 ribbon\n(team ICD)',
}


def main():
    lib_path = os.path.join(OUT, 'IOBC_V3.kicad_sym')
    with open(lib_path, 'w') as f:
        f.write(symbols.library())
    lib = Library({'IOBC_V3': lib_path})
    proj = Project('secondary_v3', lib, DATE, REV, 'IOBC capstone - Connor Cottongame')
    r = Sheet(proj, 'root', 'secondary_v3.kicad_sch', 'IOBC secondary board', 1, 'Rev N schematic')
    specs = [
        ('Power input and bus', 'power_bus.kicad_sch', 'Battery input, DC bus, bus sense and fused output', power_bus, 'A4'),
        ('Auxiliary supplies', 'aux_supplies.kicad_sch', '12 V, 5 V and 3.3 V from the battery bus', aux_supplies, 'A4'),
        ('Half bridges', 'half_bridges.kicad_sch', 'Three UCC27282 / CSD19534KCS half-bridge legs', half_bridges, 'A3'),
        ('Current sensing', 'current_sensing.kicad_sch', 'Phase A/B and battery current', current_sensing, 'A4'),
        ('Mode relays and outputs', 'mode_relays.kicad_sch', 'Motor / transformer selection and power outputs', mode_relays, 'A4'),
        ('Hall interface', 'hall.kicad_sch', 'Hall sensor supply and conditioning', hall, 'A4'),
        ('Controller interface', 'controller_interface.kicad_sch', '40-pin ribbon to the controller', controller_interface, 'A4'),
    ]
    sheets = []
    for k, (name, fn, title, _, paper) in enumerate(specs):
        s = Sheet(proj, name, fn, title, k + 2, 'Rev N', paper=paper)
        s.box_text = BOX_TEXT[name]
        sheets.append(s)
    for s, spec in zip(sheets, specs):
        spec[3](s)
    root(r, sheets)
    proj.write(OUT)
    print('wrote', len(proj.sheets), 'sheets to', OUT)


if __name__ == '__main__':
    main()
