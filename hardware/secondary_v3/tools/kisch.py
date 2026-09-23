"""Small KiCad 9 schematic writer.

Places library symbols, draws wires, and connects pins to nets with a short
stub plus a label or power symbol. Nets that appear on more than one sheet
get global labels; nets used on one sheet get local labels.
"""

import math
import os
import uuid

from sexp import parse, dump, find, find_all, q, unq

KICAD_SYMBOLS = '/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols'
NS = uuid.UUID('6f1d3c1e-4b7a-4f0e-9a51-5e1ab0c0ffee')
POWER_NETS = {'GND': 'power:GND', '+12V': 'power:+12V', '+5V': 'power:+5V', '+3V3': 'power:+3V3'}
GRID = 1.27


def uid(*parts):
    return str(uuid.uuid5(NS, '/'.join(str(p) for p in parts)))


def fmt(v):
    v = round(v, 4)
    if v == int(v):
        return str(int(v))
    return ('%.4f' % v).rstrip('0').rstrip('.')


def snap(v):
    return round(round(v / GRID) * GRID, 4)


# ----------------------------------------------------------------- libraries

class Library:
    def __init__(self, extra_libs):
        self.files = {}
        self.extra = extra_libs  # nickname -> path

    def _load(self, nick):
        if nick not in self.files:
            path = self.extra.get(nick) or os.path.join(KICAD_SYMBOLS, nick + '.kicad_sym')
            root = parse(open(path).read())[0]
            self.files[nick] = {unq(s[1]): s for s in find_all(root, 'symbol')}
        return self.files[nick]

    def symbol(self, lib_id):
        """Return a flattened copy of a library symbol named lib_id."""
        nick, name = lib_id.split(':', 1)
        syms = self._load(nick)
        sym = syms[name]
        ex = find(sym, 'extends')
        if ex is None:
            return _deepcopy(sym)
        parent = _deepcopy(syms[unq(ex[1])])
        pname = unq(ex[1])
        child_props = {unq(p[1]): p for p in find_all(sym, 'property')}
        out = [parent[0], q(name)]
        for item in parent[2:]:
            if isinstance(item, list) and item[0] == 'property' and unq(item[1]) in child_props:
                out.append(_deepcopy(child_props.pop(unq(item[1]))))
            elif isinstance(item, list) and item[0] == 'symbol':
                sub = _deepcopy(item)
                sub[1] = q(unq(sub[1]).replace(pname + '_', name + '_', 1))
                out.append(sub)
            else:
                out.append(item)
        for p in child_props.values():
            out.insert(2, _deepcopy(p))
        return out

    def pins(self, lib_id, unit):
        sym = self.symbol(lib_id)
        name = lib_id.split(':', 1)[1]
        res = {}
        for sub in find_all(sym, 'symbol'):
            sname = unq(sub[1])
            u = int(sname[len(name) + 1:].split('_')[0])
            if u not in (0, unit):
                continue
            for p in find_all(sub, 'pin'):
                at = find(p, 'at')
                num = unq(find(p, 'number')[1])
                res[num] = (float(at[1]), float(at[2]), float(at[3]), p[1])
        return res


def _deepcopy(x):
    return [_deepcopy(i) for i in x] if isinstance(x, list) else x


def embed(sym, lib_id):
    s = _deepcopy(sym)
    s[1] = q(lib_id)
    return s


# ----------------------------------------------------------------- geometry

def rot(x, y, r):
    a = math.radians(r)
    return x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)


DIRS = {0: (1, 0), 90: (0, -1), 180: (-1, 0), 270: (0, 1)}  # schematic screen directions


class Pin:
    def __init__(self, x, y, out_dir, etype):
        self.x, self.y, self.dir, self.etype = x, y, out_dir, etype

    @property
    def pt(self):
        return (self.x, self.y)


class Part:
    def __init__(self, sheet, lib_id, ref, at, r, unit, props, mirror=False):
        self.sheet, self.lib_id, self.ref, self.at, self.r, self.unit, self.props = sheet, lib_id, ref, at, r, unit, props
        self.mirror = mirror  # left-right mirror (KiCad "mirror y"), only used with r=0

    def pin(self, num):
        lx, ly, ang, etype = self.sheet.proj.lib.pins(self.lib_id, self.unit)[str(num)]
        if self.mirror:
            lx, ang = -lx, (180 - ang) % 360
        dx, dy = rot(lx, ly, self.r)
        x = snap(self.at[0] + dx)
        y = snap(self.at[1] - dy)
        out = (ang + 180 + self.r) % 360
        return Pin(x, y, int(round(out)) % 360, etype)


# ----------------------------------------------------------------- sheet

class Sheet:
    def __init__(self, proj, name, filename, title, page, comment='', paper='A4'):
        self.proj, self.name, self.filename, self.title, self.page, self.comment = proj, name, filename, title, page, comment
        self.paper = paper
        self.box_text = ''
        self.uuid = uid('sheet', filename)
        self.parts = []
        self.wires = []
        self.labels = []  # (net, x, y, angle)
        self.powers = []  # (net, x, y, rot)
        self.nocons = []
        self.texts = []
        self.junction_pts = []
        self.pwr_n = 0
        proj.sheets.append(self)

    # --- placement
    def place(self, lib_id, ref, value, at, r=0, unit=1, footprint='', mpn='', datasheet='',
              description='', dnp=False, ref_pos=None, val_pos=None, hide_value=False, fields=None,
              mirror=False, in_bom=True):
        at = (snap(at[0]), snap(at[1]))
        props = dict(value=value, footprint=footprint, mpn=mpn, datasheet=datasheet,
                     description=description, dnp=dnp, ref_pos=ref_pos, val_pos=val_pos,
                     hide_value=hide_value, fields=fields or {}, in_bom=in_bom)
        p = Part(self, lib_id, ref, at, r, unit, props, mirror)
        self.parts.append(p)
        self.proj.refs.setdefault(ref, []).append((self.name, unit))
        return p

    def wire(self, *pts):
        pts = [(snap(x), snap(y)) for x, y in pts]
        for a, b in zip(pts, pts[1:]):
            if a != b:
                self.wires.append((a, b))

    def label(self, net, x, y, angle=0):
        self.labels.append((net, snap(x), snap(y), angle))
        self.proj.net_sheets.setdefault(net, set()).add(self.name)

    def power(self, net, x, y, direction):
        """Place a power symbol whose graphic points in `direction`."""
        if net == 'GND':
            r = {270: 0, 0: 90, 90: 180, 180: 270}[direction]
        elif net == 'PWR_FLAG':
            r = {90: 0, 180: 90, 270: 180, 0: 270}[direction]
        else:
            r = {90: 0, 180: 90, 270: 180, 0: 270}[direction]
        self.powers.append((net, snap(x), snap(y), r))

    def conn(self, part, pin, net, length=2.54):
        """Stub out from a pin and attach a label or power symbol."""
        p = part.pin(pin)
        dx, dy = DIRS[p.dir]
        end = (p.x + dx * length, p.y + dy * length)
        if length:
            self.wire(p.pt, end)
        if net in POWER_NETS:
            self.power(net, end[0], end[1], p.dir)
        else:
            self.label(net, end[0], end[1], p.dir)
        return end

    def nc(self, part, pin):
        p = part.pin(pin)
        self.nocons.append((p.x, p.y))

    def text(self, s, x, y, size=1.27, bold=False):
        self.texts.append((s, snap(x), snap(y), size, bold))

    def flag(self, x, y, direction=90):
        self.power('PWR_FLAG', x, y, direction)

    # --- serialisation
    def _points(self):
        pts = {}

        def add(pt):
            pts[pt] = pts.get(pt, 0) + 1
        for a, b in self.wires:
            add(a)
            add(b)
        for part in self.parts:
            for num in self.proj.lib.pins(part.lib_id, part.unit):
                add(part.pin(num).pt)
        return pts

    def build(self, root_uuid, project):
        lib = self.proj.lib
        path = '/%s/%s' % (root_uuid, self.uuid) if self.name != 'root' else '/%s' % root_uuid
        used = {}
        for part in self.parts:
            used[part.lib_id] = lib.symbol(part.lib_id)
        for net, *_ in self.powers:
            lid = 'power:PWR_FLAG' if net == 'PWR_FLAG' else POWER_NETS[net]
            used[lid] = lib.symbol(lid)
        out = ['kicad_sch', ['version', '20250114'], ['generator', '"eeschema"'],
               ['generator_version', '"9.0"'], ['uuid', q(self.uuid if self.name != 'root' else root_uuid)],
               ['paper', q(self.paper)],
               ['title_block', ['title', q(self.title)], ['date', q(self.proj.date)], ['rev', q(self.proj.rev)],
                ['company', q(self.proj.company)], ['comment', '1', q(self.comment)]]]
        out.append(['lib_symbols'] + [embed(s, lid) for lid, s in sorted(used.items())])

        # junctions where three or more connection points meet
        for pt, n in sorted(self._points().items()):
            if n >= 3:
                out.append(['junction', ['at', fmt(pt[0]), fmt(pt[1])], ['diameter', '0'],
                            ['color', '0', '0', '0', '0'], ['uuid', q(uid(self.name, 'j', pt))]])
        for pt in self.nocons:
            out.append(['no_connect', ['at', fmt(pt[0]), fmt(pt[1])], ['uuid', q(uid(self.name, 'nc', pt))]])
        for i, (a, b) in enumerate(self.wires):
            out.append(['wire', ['pts', ['xy', fmt(a[0]), fmt(a[1])], ['xy', fmt(b[0]), fmt(b[1])]],
                        ['stroke', ['width', '0'], ['type', 'default']], ['uuid', q(uid(self.name, 'w', i, a, b))]])
        for i, (net, x, y, ang) in enumerate(self.labels):
            just = 'left' if ang in (0, 90) else 'right'
            if len(self.proj.net_sheets.get(net, ())) > 1:
                out.append(['global_label', q(net), ['shape', 'passive'], ['at', fmt(x), fmt(y), str(ang)],
                            ['fields_autoplaced', 'yes'],
                            ['effects', ['font', ['size', '1.27', '1.27']], ['justify', just]],
                            ['uuid', q(uid(self.name, 'gl', i, net))],
                            ['property', '"Intersheetrefs"', '"${INTERSHEET_REFS}"', ['at', fmt(x), fmt(y), '0'],
                             ['effects', ['font', ['size', '1.27', '1.27']], ['justify', just], ['hide', 'yes']]]])
            else:
                out.append(['label', q(net), ['at', fmt(x), fmt(y), str(ang)],
                            ['effects', ['font', ['size', '1.27', '1.27']], ['justify', just, 'bottom']],
                            ['uuid', q(uid(self.name, 'l', i, net))]])
        for s, x, y, size, bold in self.texts:
            font = ['font', ['size', fmt(size), fmt(size)]]
            if bold:
                font.append(['bold', 'yes'])
            out.append(['text', q(s), ['exclude_from_sim', 'no'], ['at', fmt(x), fmt(y), '0'],
                        ['effects', font, ['justify', 'left', 'top']], ['uuid', q(uid(self.name, 't', s[:40], x, y))]])
        for part in self.parts:
            out.append(self._symbol(part, path, project))
        for i, (net, x, y, r) in enumerate(self.powers):
            self.pwr_n += 1
            lid = 'power:PWR_FLAG' if net == 'PWR_FLAG' else POWER_NETS[net]
            ref = '#FLG%s%02d' % (self.page, i) if net == 'PWR_FLAG' else '#PWR%s%03d' % (self.page, i)
            val_off = {0: (0, -3.81), 90: (-3.81, 0), 180: (0, 3.81), 270: (3.81, 0)}
            if net == 'GND':
                val_off = {0: (0, 3.81), 90: (3.81, 0), 180: (0, -3.81), 270: (-3.81, 0)}
            vx, vy = val_off[r]
            fang = '90' if r in (90, 270) else '0'
            hide_val = net == 'PWR_FLAG' or (net == 'GND' and r != 0)
            out.append(['symbol', ['lib_id', q(lid)], ['at', fmt(x), fmt(y), str(r)], ['unit', '1'],
                        ['exclude_from_sim', 'no'], ['in_bom', 'yes'], ['on_board', 'yes'], ['dnp', 'no'],
                        ['uuid', q(uid(self.name, 'pwr', i, net, x, y))],
                        ['property', '"Reference"', q(ref), ['at', fmt(x), fmt(y), '0'],
                         ['effects', ['font', ['size', '1.27', '1.27']], ['hide', 'yes']]],
                        ['property', '"Value"', q(net), ['at', fmt(x + vx), fmt(y + vy), fang],
                         ['effects', ['font', ['size', '1.27', '1.27']]] + ([['hide', 'yes']] if hide_val else [])],
                        ['property', '"Footprint"', '""', ['at', fmt(x), fmt(y), '0'],
                         ['effects', ['font', ['size', '1.27', '1.27']], ['hide', 'yes']]],
                        ['pin', '"1"', ['uuid', q(uid(self.name, 'pwrpin', i))]],
                        ['instances', ['project', q(project), ['path', q(path), ['reference', q(ref)], ['unit', '1']]]]])
        for sh in self.proj.sheets:
            if self.name == 'root' and sh.name != 'root':
                out.append(sh._sheet_symbol(root_uuid, project))
        if self.name == 'root':
            out.append(['sheet_instances', ['path', '"/"', ['page', '"1"']]])
        out.append(['embedded_fonts', 'no'])
        return dump(out) + '\n'

    def _symbol(self, part, path, project):
        pr = part.props
        x, y = part.at
        pins = self.proj.lib.pins(part.lib_id, part.unit)
        ref_pos = pr['ref_pos'] or (x + 2.54, y - 1.27)
        val_pos = pr['val_pos'] or (x + 2.54, y + 1.27)
        # KiCad mirrors field justification along with a mirrored symbol
        just = ['justify', 'right' if part.mirror else 'left']

        # field angles are stored relative to the symbol, so a rotated part needs 90 to read horizontally
        fang = '90' if part.r in (90, 270) else '0'

        def prop(name, value, pos, hide=False, justify=True):
            eff = ['effects', ['font', ['size', '1.27', '1.27']]]
            if justify:
                eff.append(just)
            if hide:
                eff.append(['hide', 'yes'])
            return ['property', q(name), q(value), ['at', fmt(pos[0]), fmt(pos[1]), fang], eff]
        body = ['symbol', ['lib_id', q(part.lib_id)], ['at', fmt(x), fmt(y), str(part.r)]]
        if part.mirror:
            body.append(['mirror', 'y'])
        body += [['unit', str(part.unit)],
                ['exclude_from_sim', 'no'], ['in_bom', 'yes' if pr['in_bom'] else 'no'], ['on_board', 'yes'],
                ['dnp', 'yes' if pr['dnp'] else 'no'], ['uuid', q(uid(self.name, 'sym', part.ref, part.unit))]]
        body += [
                prop('Reference', part.ref, ref_pos),
                prop('Value', pr['value'], val_pos, hide=pr['hide_value']),
                prop('Footprint', pr['footprint'], (x, y), hide=True),
                prop('Datasheet', pr['datasheet'], (x, y), hide=True),
                prop('Description', pr['description'], (x, y), hide=True)]
        if pr['mpn']:
            body.append(prop('MPN', pr['mpn'], (x, y), hide=True))
        for k, v in pr['fields'].items():
            body.append(prop(k, v, (x, y), hide=True))
        for num in pins:
            body.append(['pin', q(num), ['uuid', q(uid(self.name, 'pin', part.ref, part.unit, num))]])
        body.append(['instances', ['project', q(project),
                                   ['path', q(path), ['reference', q(part.ref)], ['unit', str(part.unit)]]]])
        return body

    # sheet symbol drawn on the root page
    def _sheet_symbol(self, root_uuid, project):
        x, y, w, h = self.box
        return ['sheet', ['at', fmt(x), fmt(y)], ['size', fmt(w), fmt(h)], ['exclude_from_sim', 'no'],
                ['in_bom', 'yes'], ['on_board', 'yes'], ['dnp', 'no'], ['fields_autoplaced', 'yes'],
                ['stroke', ['width', '0.1524'], ['type', 'solid']], ['fill', ['color', '0', '0', '0', '0.0000']],
                ['uuid', q(self.uuid)],
                ['property', '"Sheetname"', q(self.name), ['at', fmt(x), fmt(y - 0.7), '0'],
                 ['effects', ['font', ['size', '1.27', '1.27']], ['justify', 'left', 'bottom']]],
                ['property', '"Sheetfile"', q(self.filename), ['at', fmt(x), fmt(y + h + 0.6), '0'],
                 ['effects', ['font', ['size', '1.27', '1.27']], ['justify', 'left', 'top']]],
                ['instances', ['project', q(project), ['path', q('/' + root_uuid), ['page', q(str(self.page))]]]]]


class Project:
    def __init__(self, name, lib, date, rev, company):
        self.name, self.lib, self.date, self.rev, self.company = name, lib, date, rev, company
        self.sheets = []
        self.refs = {}
        self.net_sheets = {}
        self.root_uuid = uid('root', name)

    def write(self, outdir):
        dup = {r: v for r, v in self.refs.items() if len(v) != len(set(v))}
        assert not dup, 'duplicate references: %s' % dup
        for sh in self.sheets:
            text = sh.build(self.root_uuid, self.name)
            with open(os.path.join(outdir, sh.filename), 'w') as f:
                f.write(text)
