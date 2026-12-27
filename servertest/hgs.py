# VMFA-224 Skunkworks, coffeeware: see LICENSE
# Copyright (C) 2026 VMFA-224 Skunkworks contributors
"""Reader for HGS logger lines in a dcs.log (mqscan / flightscan / flightscan2). Used by the analyze_*.py scripts here."""
import re, csv
KT = 1.943844
_kv = re.compile(r'(\w+)=(-?[\d.]+|-)(?=\s|$)')
_ts = re.compile(r'^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d\.\d+)')


class Run:
    def __init__(self):
        self.W, self.F, self.EV, self.PH, self.S, self.DESC, self.FRAME, self.HB, self.notes = {}, {}, {}, {}, [], {}, [], [], []
        self.start_line = self.wall0 = None
        self.mode = None


def read(path, which=-1):
    """which: index of the 'groundscan running' marker to start from (-1 = the last logger start in the file)."""
    lines = open(path, errors='replace').read().splitlines()
    starts = [i for i, l in enumerate(lines) if 'HGS groundscan running' in l]
    r = Run()
    if not starts:
        r.notes.append('no logger start line in the file'); i0, i1 = 0, len(lines)
    else:
        k = starts[which]; i0 = k
        later = [s for s in starts if s > k]
        i1 = later[0] if later else len(lines)
        r.start_line = lines[k]
        m = _ts.match(lines[k]); r.wall0 = m.group(1) if m else None
        r.mode = 'deck' if 'deck run' in lines[k] else 'runway'
    # the DESC / first lines can precede the marker by a tick only in theory; logger prints the marker last at load, so look back 40 lines
    for l in lines[max(0, i0 - 40):i1]:
        i = l.find('HGS ')
        if i < 0:
            if ('HNP4' in l or 'MQST' in l) and 'FRAME frames=' in l:
                m = re.search(r'frames=(\d+) mean=([\d.]+)ms max=([\d.]+)ms p99=([\d.]+)ms', l)
                t = _ts.match(l)
                if m: r.FRAME.append((t.group(1) if t else '', int(m.group(1)), float(m.group(2)), float(m.group(3)), float(m.group(4))))
            if '): HB model=' in l:
                m = re.search(r'HB model=([\d.-]+) real=([\d.-]+)', l)
                if m: r.HB.append((float(m.group(1)), float(m.group(2))))
            continue
        s = l[i + 4:].rstrip()
        m = re.match(r'([WF]) t=([\d.]+) u=(.+?) (?:phase=(\S+) |(?=air=))(.*)', s)
        if m:
            d = {k: (float(v) if v != '-' else None) for k, v in _kv.findall(m.group(5))}
            d['t'] = float(m.group(2)); d['phase'] = m.group(4)
            (r.W if m.group(1) == 'W' else r.F).setdefault(m.group(3), []).append(d)
            continue
        m = re.match(r'S t=([\d.]+) ship=(.+?) x=(.*)', s)
        if m:
            d = {k: float(v) for k, v in _kv.findall('x=' + m.group(3)) if v != '-'}
            d['t'] = float(m.group(1)); r.S.append(d)
            continue
        m = re.match(r'EVENT (\w+) (.+?) t=([\d.]+) phase=(\S+)(.*)', s)
        if m:
            rest = m.group(5)
            c = re.search(r'comment=\[(.*)\]', rest)
            pl = re.search(r'place=(\S+)', rest)
            d = {k: float(v) for k, v in _kv.findall(re.sub(r'comment=\[.*\]', '', rest)) if v != '-'}
            d['t'] = float(m.group(3)); d['name'] = m.group(1); d['phase'] = m.group(4)
            d['comment'] = c.group(1) if c else None; d['place'] = pl.group(1) if pl else None
            r.EV.setdefault(m.group(2), []).append(d)
            continue
        m = re.match(r'PHASE t=([\d.]+) (.+?) (\S+) -> (\S+) \(', s)
        if m:
            r.PH.setdefault(m.group(2), []).append((float(m.group(1)), m.group(4)))
            continue
        m = re.match(r'DESC (.+?) type=(.+?) massEmpty=(\S+) fuelMassMax=(\S+) massMax=(\S+)', s)
        if m:
            r.DESC[m.group(1)] = dict(type=m.group(2), massEmpty=m.group(3), fuelMassMax=m.group(4), massMax=m.group(5))
            continue
        if 'ERROR' in s or 'not present' in s or 'retired' in s or 'stop here' in s:
            r.notes.append(s)
    return r


def write_csv(r, path):
    keys = []
    rows = []
    for u, ws in r.W.items():
        for d in ws:
            row = dict(u=u, **d)
            for k in row:
                if k not in keys: keys.append(k)
            rows.append(row)
    rows.sort(key=lambda x: (x['u'], x['t']))
    with open(path, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for row in rows: w.writerow({k: ('' if v is None else v) for k, v in row.items()})
    return len(rows)
