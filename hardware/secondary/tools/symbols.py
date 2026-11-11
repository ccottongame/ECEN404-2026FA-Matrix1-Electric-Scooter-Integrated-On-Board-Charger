"""Project symbol library (IOBC_V3) with exact package pin maps."""

from sexp import dump, q

SYMBOLS = [
    # name, ref, value, footprint, datasheet, description, body (x1, y1, x2, y2),
    # pins: (number, name, type, x, y, angle, length)
    dict(name='UCC27282D', ref='U', footprint='Package_SO:SOIC-8_3.9x4.9mm_P1.27mm',
         datasheet='https://www.ti.com/lit/ds/symlink/ucc27282.pdf',
         description='120 V half-bridge gate driver, 3 A, input interlock, 5 V UVLO, SOIC-8',
         body=(-10.16, 7.62, 10.16, -7.62),
         pins=[('5', 'HI', 'input', -15.24, 1.27, 0, 5.08), ('6', 'LI', 'input', -15.24, -1.27, 0, 5.08),
               ('2', 'HB', 'passive', 15.24, 3.81, 180, 5.08), ('3', 'HO', 'output', 15.24, 1.27, 180, 5.08),
               ('4', 'HS', 'passive', 15.24, -1.27, 180, 5.08), ('8', 'LO', 'output', 15.24, -3.81, 180, 5.08),
               ('1', 'VDD', 'power_in', 0, 12.7, 270, 5.08), ('7', 'VSS', 'power_in', 0, -12.7, 90, 5.08)]),
    dict(name='TMCS1133', ref='U', footprint='IOBC_V3:TI_DVG0010A',
         datasheet='https://www.ti.com/lit/ds/symlink/tmcs1133.pdf',
         description='Isolated Hall-effect current sensor, SOIC-10 (DVG). OC to GND and VOC to VS when unused',
         body=(-10.16, 7.62, 10.16, -7.62),
         pins=[('1', 'IN+', 'passive', -15.24, 2.54, 0, 5.08), ('2', 'IN-', 'passive', -15.24, -2.54, 0, 5.08),
               ('6', 'VOUT', 'output', 15.24, 2.54, 180, 5.08), ('8', 'VOC', 'input', 15.24, 0, 180, 5.08),
               ('7', 'OC', 'passive', 15.24, -2.54, 180, 5.08), ('4', 'ALERT', 'passive', 15.24, -5.08, 180, 5.08),
               ('5', 'NC', 'no_connect', -15.24, -5.08, 0, 5.08),
               ('9', 'VS', 'power_in', -2.54, 12.7, 270, 5.08), ('10', 'VS', 'power_in', 2.54, 12.7, 270, 5.08),
               ('3', 'GND', 'power_in', 0, -12.7, 90, 5.08)]),
    dict(name='TSR_1-48120WI', ref='U', footprint='IOBC_V3:TRACO_TSR1WI_Vertical',
         datasheet='https://www.tracopower.com/sites/default/files/products/datasheets/tsr1wi_datasheet.pdf',
         description='TRACO TSR 1WI buck module, 17-72 V in, 12 V 1 A out, SIP-3 with two floating case tabs',
         body=(-7.62, 5.08, 7.62, -2.54),
         pins=[('1', 'VIN', 'power_in', -12.7, 2.54, 0, 5.08), ('3', 'VOUT', 'power_out', 12.7, 2.54, 180, 5.08),
               ('2', 'GND', 'power_in', 0, -7.62, 90, 5.08),
               ('4', 'CASE', 'passive', -5.08, -7.62, 90, 5.08), ('5', 'CASE', 'passive', 5.08, -7.62, 90, 5.08)]),
    dict(name='R-78E5.0-1.0', ref='U', footprint='IOBC_V3:RECOM_R78E_1A',
         datasheet='https://recom-power.com/pdf/Innoline/R-78E-1.0.pdf',
         description='RECOM R-78E buck module, 8-28 V in, 5 V 1 A out, SIP-3',
         body=(-7.62, 5.08, 7.62, -2.54),
         pins=[('1', 'VIN', 'power_in', -12.7, 2.54, 0, 5.08), ('3', 'VOUT', 'power_out', 12.7, 2.54, 180, 5.08),
               ('2', 'GND', 'power_in', 0, -7.62, 90, 5.08)]),
]


def _pin(num, name, etype, x, y, ang, length):
    return ['pin', etype, 'line', ['at', str(x), str(y), str(ang)], ['length', str(length)],
            ['name', q(name), ['effects', ['font', ['size', '1.27', '1.27']]]],
            ['number', q(num), ['effects', ['font', ['size', '1.27', '1.27']]]]]


def _prop(name, value, x, y, hide=False):
    eff = ['effects', ['font', ['size', '1.27', '1.27']]]
    if hide:
        eff.append(['hide', 'yes'])
    return ['property', q(name), q(value), ['at', str(x), str(y), '0'], eff]


def library():
    out = ['kicad_symbol_lib', ['version', '20241209'], ['generator', '"iobc_build"'], ['generator_version', '"9.0"']]
    for s in SYMBOLS:
        x1, y1, x2, y2 = s['body']
        sym = ['symbol', q(s['name']), ['pin_names', ['offset', '1.016']], ['exclude_from_sim', 'no'],
               ['in_bom', 'yes'], ['on_board', 'yes'],
               _prop('Reference', s['ref'], x1, y1 + 1.27),
               _prop('Value', s['name'], x1, y2 - 1.27),
               _prop('Footprint', s['footprint'], 0, 0, True),
               _prop('Datasheet', s['datasheet'], 0, 0, True),
               _prop('Description', s['description'], 0, 0, True),
               ['symbol', q(s['name'] + '_0_1'),
                ['rectangle', ['start', str(x1), str(y1)], ['end', str(x2), str(y2)],
                 ['stroke', ['width', '0.254'], ['type', 'default']], ['fill', ['type', 'background']]]],
               ['symbol', q(s['name'] + '_1_1')] + [_pin(*p) for p in s['pins']],
               ['embedded_fonts', 'no']]
        out.append(sym)
    return dump(out) + '\n'
