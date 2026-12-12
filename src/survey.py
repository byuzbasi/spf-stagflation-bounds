"""Read annual HICP and GDP histograms directly from the ECB round archive."""

import csv
import re
from decimal import Decimal as D
from hashlib import sha256
from io import BytesIO
from zipfile import ZipFile

URL = "https://www.ecb.europa.eu/stats/prices/indic/forecast/shared/files/SPF_individual_forecasts_by_round.zip"
SHA = "2cc90b6aba837821b9ad50187630394084b471a242fce2bfb710aae681084b71"
TS = [f"{y}Q{q}" for y in range(1999, 2027) for q in range(1, 5)]
RULES = ("exact", "digits", "half")
FILTERS = ("linked", "reported", "valid", "exact")


def check(raw):
    actual = sha256(raw).hexdigest()
    if actual != SHA:
        raise ValueError(
            f"Unexpected ECB vintage ({actual}). Expected {SHA}. Supply the original ZIP with --archive."
        )
    return raw


def section(rows, start):
    header = rows[start]
    assert header[:3] == ['TARGET_PERIOD', 'FCT_SOURCE', 'POINT']
    bins = [a for a in header[3:] if a]
    assert bins == header[3 : 3 + len(bins)]
    observations = {}
    for row in rows[start + 1 :]:
        if not row or not re.match(r'^\d{4}', row[0]):
            break
        if len(row[0]) != 4:
            continue
        key = tuple(row[:2])
        assert key not in observations and key[1].isdigit()
        raw = row[3 : 3 + len(bins)]
        vals = [D(v) for v in raw if v.strip()]
        status = int(bool(vals))
        if vals and min(vals) >= 0 and max(vals) <= 100 and abs(sum(vals) - 100) < D('1e-7'):
            status = 2 + int(sum(vals) == 100)
        # Only an exact-total histogram contributes its contents. Preserve precision.
        cells = None
        if status == 3:
            assert len(raw) == len(bins)
            cells = tuple(str(D(v)) if v.strip() else '0' for v in raw)
        observations[key] = (status, cells)
    return bins, observations


def cuts(t, h, g):
    m = g.index('F1_0T1_4')
    assert g[m - 2 : m + 1] == ['F0_0T0_4', 'F0_5T0_9', 'F1_0T1_4']
    if t < '2024Q4':
        j = k = h.index('F3_0T3_4')
        assert h[j - 1] == 'F2_5T2_9' and h[j + 1] in ('F3_5', 'F3_5T3_9')
    else:
        k = h.index('F2_8T3_2')
        assert h[k - 1 : k + 3] == ['F2_3T2_7', 'F2_8T3_2', 'F3_3T3_7', 'F3_8T4_2']
        j = k + 1
    return j, k, m


def read(raw):
    records = {}
    with ZipFile(BytesIO(check(raw))) as z:
        assert sorted(z.namelist()) == [t + '.csv' for t in TS]
        for t in TS:
            rows = list(csv.reader(z.read(t + '.csv').decode('latin1').splitlines()))
            (pos,) = [
                i
                for i, r in enumerate(rows)
                if r and r[0].startswith('GROWTH EXPECTATIONS; YEAR-ON-YEAR CHANGE IN REAL GDP')
            ]
            h, p = section(rows, 1)
            g, q = section(rows, pos + 1)
            cut = cuts(t, h, g)
            records[t] = {}
            for key in p.keys() | q.keys():
                a, x = p.get(key, (0, None))
                b, y = q.get(key, (0, None))
                records[t][key] = (min(a, b), x, y, *cut)
    return records


def match(records):
    levels = [d[0] for t in TS for (y, _), d in records[t].items() if int(y) == int(t[:4]) + 1]
    assert [sum(a >= i for a in levels) for i in range(4)] == [6438, 5561, 5556, 5309]
    sets = {}
    for t, u in zip(TS, TS[1:]):
        sets[t] = {f: set() for f in FILTERS}
        for y, i in records[t].keys() & records[u].keys():
            if int(y) != int(t[:4]) + 1:
                continue
            level = min(records[s][y, i][0] for s in (t, u))
            for f in FILTERS[: level + 1]:
                sets[t][f].add(i)
    assert [sum(len(d[f]) for d in sets.values()) for f in FILTERS] == [5532, 4723, 4715, 4442]
    assert len(set.union(*(d['exact'] for d in sets.values()))) == 104
    assert sum(len(d['exact']) for t, d in sets.items() if t.endswith('Q4')) == 1154
    return sets
