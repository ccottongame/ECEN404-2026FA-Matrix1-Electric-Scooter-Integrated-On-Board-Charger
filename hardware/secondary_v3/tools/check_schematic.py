"""Check the Rev N schematic netlist against an independent pin-by-pin spec.

Run from this directory:  python3 check_schematic.py
Exports a fresh netlist with kicad-cli, then checks every specified pin's net,
the intra-block chains, and that every symbol pin has a footprint pad.
Exit code 1 on any mismatch.
"""

import os
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.join(HERE, '..')
KFP = '/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints/'


def netlist():
    out = os.path.join(tempfile.mkdtemp(), 'net.xml')
    subprocess.run(['kicad-cli', 'sch', 'export', 'netlist', '--format', 'kicadxml', '-o', out,
                    os.path.join(PROJ, 'secondary_v3.kicad_sch')], check=True, capture_output=True)
    return ET.parse(out)


def spec():
    exp = {}

    def e(ref, pin, net):
        exp[(ref, str(pin))] = net

    for i, leg in enumerate('ABC'):
        b = 300 + 100 * i
        sw = 'SW_' + leg
        for p, n in [(1, '+12V'), (2, 'HB_' + leg), (3, 'HO_' + leg), (4, sw), (5, 'PWM_%sH' % leg),
                     (6, 'PWM_%sL' % leg), (7, 'GND'), (8, 'LO_' + leg)]:
            e('U%d' % (b + 1), p, n)
        e('Q%d' % (b + 1), 1, 'GH_' + leg), e('Q%d' % (b + 1), 2, 'DC_BUS'), e('Q%d' % (b + 1), 3, sw)
        e('Q%d' % (b + 2), 1, 'GL_' + leg), e('Q%d' % (b + 2), 2, sw), e('Q%d' % (b + 2), 3, 'GND')
        for r, a, c in [(1, 'PWM_%sH' % leg, 'GND'), (2, 'PWM_%sL' % leg, 'GND'), (3, 'HO_' + leg, 'GH_' + leg),
                        (4, 'GH_' + leg, sw), (5, 'LO_' + leg, 'GL_' + leg), (6, 'GL_' + leg, 'GND')]:
            e('R%d' % (b + r), 1, a), e('R%d' % (b + r), 2, c)
        e('R%d' % (b + 7), 1, sw), e('C%d' % (b + 6), 2, 'GND')
        e('C%d' % (b + 1), 1, '+12V'), e('C%d' % (b + 1), 2, 'GND')
        e('C%d' % (b + 2), 1, 'HB_' + leg), e('C%d' % (b + 2), 2, sw)
        for k in (3, 4, 5):
            e('C%d' % (b + k), 1, 'DC_BUS'), e('C%d' % (b + k), 2, 'GND')
        e('D%d' % (b + 1), 1, 'HO_' + leg), e('D%d' % (b + 1), 2, sw)      # cathode HO, anode HS
        e('D%d' % (b + 2), 1, 'LO_' + leg), e('D%d' % (b + 2), 2, 'GND')   # cathode LO, anode VSS
        e('TP%d' % (b + 1), 1, 'GH_' + leg), e('TP%d' % (b + 2), 1, 'GL_' + leg), e('TP%d' % (b + 3), 1, sw)

    e('J2', 1, 'GND'), e('J2', 2, 'BAT_IN')                  # XT60: pad 1 negative
    for c in ('C101', 'C102', 'R101'):
        e(c, 1, 'DC_BUS'), e(c, 2, 'GND')
    e('R102', 1, 'DC_BUS'), e('R102', 2, 'V_BAT'), e('R103', 1, 'V_BAT'), e('R103', 2, 'GND')
    e('C103', 1, 'V_BAT'), e('C103', 2, 'GND')
    e('F101', 1, 'DC_BUS'), e('F101', 2, 'BUS_OUT'), e('J6', 1, 'GND'), e('J6', 2, 'BUS_OUT')
    e('TP101', 1, 'DC_BUS'), e('TP102', 1, 'GND')

    e('F201', 1, 'DC_BUS'), e('F201', 2, 'AUX_IN'), e('C201', 1, 'AUX_IN'), e('C201', 2, 'GND')
    e('U201', 1, 'AUX_IN'), e('U201', 2, 'GND'), e('U201', 3, '+12V')
    e('C202', 1, '+12V'), e('C202', 2, 'GND')
    e('U202', 1, '+12V'), e('U202', 2, 'GND'), e('U202', 3, '+5V')
    e('C203', 1, '+5V'), e('C203', 2, 'GND')
    e('U203', 3, '+5V'), e('U203', 1, 'GND'), e('U203', 2, '+3V3')      # AZ1117CH SOT-223: 1 GND, 2 OUT, 3 IN
    e('C204', 1, '+3V3'), e('C204', 2, 'GND')
    e('J3', 1, '+5V'), e('J3', 2, 'GND')
    e('TP201', 1, '+12V'), e('TP202', 1, '+5V'), e('TP203', 1, '+3V3')

    for u, ip, im, out, r1, r2, c in [('U601', 'SW_A', 'PHASE_A', 'I_LEG_A', 'R601', 'R602', 'C601'),
                                      ('U602', 'SW_B', 'PHASE_B', 'I_LEG_B', 'R611', 'R612', 'C611'),
                                      ('U603', 'BAT_IN', 'DC_BUS', 'I_BAT', 'R621', 'R622', 'C621')]:
        # TMCS1133 datasheet pin table: ALERT (4) and OC (7) to GND, VOC (8) to VS when unused
        for p, n in [(1, ip), (2, im), (3, 'GND'), (4, 'GND'), (7, 'GND'), (8, '+3V3'), (9, '+3V3'), (10, '+3V3')]:
            e(u, p, n)
        e(r1, 2, out), e(r2, 1, out), e(r2, 2, 'GND'), e(c, 1, '+3V3'), e(c, 2, 'GND')

    for k, leg in (('K701', 'A'), ('K702', 'B')):
        e(k, 'A1', '+12V'), e(k, 'A2', 'COIL_N'), e(k, '11', 'PHASE_' + leg)
        e(k, '12', 'MOTOR_' + leg), e(k, '14', 'XFMR_' + leg)            # 12 = NC, 14 = NO
    e('Q701', 1, 'K_XFMR_CMD'), e('Q701', 2, 'GND'), e('Q701', 3, 'COIL_N')   # FDN337N: G, S, D
    e('R701', 1, 'K_XFMR_CMD'), e('R701', 2, 'GND')
    e('D701', 1, '+12V'), e('D701', 2, 'COIL_N')
    e('J4', 1, 'MOTOR_A'), e('J4', 2, 'MOTOR_B'), e('J4', 3, 'SW_C')
    e('J5', 1, 'XFMR_A'), e('J5', 2, 'XFMR_B')

    for p, n in enumerate(['HALL_5V', 'HALL_A_IN', 'HALL_B_IN', 'HALL_C_IN', 'GND'], 1):
        e('J7', p, n)
    e('F801', 1, '+5V'), e('F801', 2, 'HALL_5V')
    e('U801', 14, '+3V3'), e('U801', 7, 'GND'), e('C804', 1, '+3V3'), e('C804', 2, 'GND')
    for k, ch in enumerate('ABC'):
        e('R%d' % (801 + 3 * k), 1, '+3V3'), e('R%d' % (801 + 3 * k), 2, 'HALL_%s_IN' % ch)
        e('R%d' % (802 + 3 * k), 1, 'HALL_%s_IN' % ch), e('C%d' % (801 + k), 2, 'GND')
        e('R%d' % (803 + 3 * k), 2, 'HALL_' + ch)

    ribbon = {2: 'PWM_AH', 4: 'PWM_AL', 6: 'PWM_BH', 8: 'PWM_BL', 10: 'PWM_CH', 12: 'PWM_CL', 16: 'V_BAT',
              18: 'I_BAT', 20: 'I_LEG_A', 22: 'I_LEG_B', 27: 'K_XFMR_CMD', 34: 'HALL_A', 35: 'HALL_B', 36: 'HALL_C'}
    ground = {1, 3, 5, 7, 9, 11, 13, 15, 17, 19, 21, 23, 25, 29, 33, 38}
    for p in range(1, 41):
        if p in ribbon:
            e('J1', p, ribbon[p])
        elif p in ground:
            e('J1', p, 'GND')
    return exp


def main():
    t = netlist()
    pin2net = {}
    for n in t.iter('net'):
        name = n.get('name').split('/')[-1]
        for x in n.iter('node'):
            pin2net[(x.get('ref'), x.get('pin'))] = name
    bad = []
    exp = spec()
    for k, v in exp.items():
        if pin2net.get(k) != v:
            bad.append('%s pin %s: expected %s, got %s' % (k[0], k[1], v, pin2net.get(k)))

    def same(*pins):
        return len({pin2net.get(p) for p in pins}) == 1
    for i, leg in enumerate('ABC'):
        b = 300 + 100 * i
        if not same(('R%d' % (b + 7), '2'), ('C%d' % (b + 6), '1')):
            bad.append('leg %s snubber R-C node' % leg)
    for u, r1 in (('U601', 'R601'), ('U602', 'R611'), ('U603', 'R621')):
        if not same((u, '6'), (r1, '1')):
            bad.append('%s VOUT to %s' % (u, r1))
    chains = {'A': ('1', '2', '3', '4'), 'B': ('5', '6', '9', '8'), 'C': ('11', '10', '13', '12')}
    for k, ch in enumerate('ABC'):
        i1, o1, i2, o2 = chains[ch]
        if not (same(('R%d' % (802 + 3 * k), '2'), ('C%d' % (801 + k), '1'), ('U801', i1))
                and same(('U801', o1), ('U801', i2)) and same(('U801', o2), ('R%d' % (803 + 3 * k), '1'))):
            bad.append('Hall %s chain' % ch)

    # every symbol pin needs a footprint pad
    for comp in t.iter('comp'):
        ref, fp = comp.get('ref'), comp.findtext('footprint')
        lib, name = fp.split(':')
        path = os.path.join(PROJ, 'IOBC_V3.pretty', name + '.kicad_mod') if lib == 'IOBC_V3' \
            else os.path.join(KFP, lib + '.pretty', name + '.kicad_mod')
        if not os.path.exists(path):
            bad.append('%s footprint missing: %s' % (ref, fp))
            continue
        pads = set(re.findall(r'\(pad "([^"]+)"', open(path).read()))
        need = {p for (r, p) in pin2net if r == ref}
        if not need <= pads:
            bad.append('%s pins without pads: %s' % (ref, sorted(need - pads)))

    comps = [c.get('ref') for c in t.iter('comp')]
    print('components: %d, specified pins: %d' % (len(comps), len(exp)))
    for b in bad:
        print('MISMATCH', b)
    print('PASS' if not bad else 'FAIL (%d)' % len(bad))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
