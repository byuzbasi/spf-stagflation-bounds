"""Assemble the frozen design and retain only aggregate results."""

from collections import defaultdict
from decimal import Inexact, localcontext
from fractions import Fraction as F
from itertools import product
from statistics import mean
from .survey import read, match, TS, RULES, FILTERS
from .bounds import EVENTS, MAIN, POP, aggregate, decisions, person, tails, path_for, crossing


def histograms(records, sets, audit):
    out = {}
    keys = {
        (s, str(int(t[:4]) + 1), i)
        for t, u in zip(TS, TS[1:])
        for i in sets[t]['exact']
        for s in (t, u)
    }
    assert len(keys) == 6061
    for ident in sorted(keys):
        t, y, i = ident
        _, p, g, j, k, m = records[t][y, i]
        for rule in RULES:
            a = [tails(p, rule, j + d, k + d, True, audit) for d in (-1, 0, 1)]
            b = [tails(g, rule, m + d, m + d, False, audit) for d in (-2, -1, 0)]
            assert all(x[0] >= z[0] and x[1] >= z[1] for x, z in zip(a, a[1:]))
            assert all(x[0] <= z[0] and x[1] <= z[1] for x, z in zip(b, b[1:]))
            out[ident, rule] = [((l, d), (h, e)) for (l, h), (d, e) in product(a, b)]
    return out


def common(rows):
    fields = ('t', 'u', 'year', 'pi', 'growth')
    groups = defaultdict(list)
    for r in rows:
        groups[tuple(r[k] for k in fields)].append(r)
    assert len(groups) == 999
    scenarios = set(product(RULES, (0, 1), POP))
    for keys, group in groups.items():
        assert (
            len(group) == 18 and {(x['rule'], x['drop14'], x['panel']) for x in group} == scenarios
        )
        row = dict(zip(fields, keys))
        row.update(
            min_lower=min(x['free_lo'] for x in group),
            max_upper=max(x['free_hi'] for x in group),
            all_down=int(all(x['free_sign'] == 'down' for x in group)),
        )
        for c in ('0', '5', '10'):
            row['all_gt' + c] = int(all(x['free_gt' + c] for x in group))
        assert row['all_gt10'] <= row['all_gt5'] <= row['all_gt0'] <= 1 - row['all_down']
        yield row


def count(block):
    return dict(
        rises=sum(x > 0 for x, y in block),
        falls=sum(y < 0 for x, y in block),
        lower=mean(F(x) for x, y in block),
        upper=mean(F(y) for x, y in block),
    )


def compute(raw, audit=True):
    if not __debug__:
        raise RuntimeError("Assertions required. Disable optimized mode.")
    with localcontext() as ctx:
        ctx.prec = 480
        ctx.traps[Inexact] = True
        records = read(raw)
        sets = match(records)
        tab = histograms(records, sets, audit)
        results, coverage, diagnostics, paths = [], [], [], []
        for t, u in zip(TS, TS[1:]):
            y = str(int(t[:4]) + 1)
            meta = dict(t=t, u=u, year=y)
            coverage.append(dict(**meta, **{f: len(sets[t][f]) for f in FILTERS}))
            clean = str(int(all(s[:4] not in ('2021', '2022') for s in (t, u))))
            for rule in RULES:
                for j, ev in enumerate(EVENTS):
                    dat = {}
                    independent = []
                    for i in sorted(sets[t]['exact'], key=int):
                        x, z = (tab[(s, y, i), rule][j] for s in (t, u))
                        dat[i] = person(x, z, audit)
                        if ev == MAIN and rule == 'exact':
                            ((a, b), (c, d)), ((e, f), (g, h)) = x, z
                            independent.append(((e * f - c * d) / 100, (g * h - a * b) / 100))
                    if ev == MAIN:
                        if independent:
                            diagnostics.append(
                                dict(**meta, model='independent', rule=rule, **count(independent))
                            )
                        pairs = [(r['free_lo'], r['free_hi']) for r in dat.values()]
                        diagnostics.append(dict(**meta, model='free', rule=rule, **count(pairs)))
                        if (t, rule) in {('2008Q2', 'digits'), ('2022Q4', 'half')}:
                            path = path_for(list(dat.values()))
                            status, root = crossing(path)
                            assert status == 'finite' and root == (
                                F(17, 540) if rule == 'digits' else F(25, 2)
                            )
                            paths.extend(
                                dict(
                                    **meta, rule=rule, delta=d, lower=l, upper=h, critical=str(root)
                                )
                                for d, l, h in path
                            )
                    for drop in (0, 1):
                        excl = {'14'} if drop else set()
                        sub = [v for k, v in dat.items() if k not in excl]
                        cnt = {p: len(sets[t][p] - excl) for p in POP}
                        assert cnt['exact'] == len(sub)
                        info = dict(
                            **meta,
                            clean=clean,
                            pi=ev[0] / 10,
                            growth=ev[1] / 10,
                            rule=rule,
                            drop14=drop
                        )
                        results.extend(decisions(sub, cnt, info))
        stats = list(aggregate(results))
        changes = [x for x in results if 'finite' in (x['status0'], x['status5'], x['status10'])]
        assert (len(results), len(stats), len(changes)) == (17982, 648, 139)
        return dict(
            transitions=results,
            summary=stats,
            breakdowns=changes,
            common=list(common(results)),
            coverage=coverage,
            diagnostics=diagnostics,
            paths=paths,
        )
