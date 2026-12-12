"""Recover all seven tables and the plotted coordinates from aggregate records."""

from decimal import Decimal as D, ROUND_HALF_UP
from fractions import Fraction as F
from .survey import FILTERS, RULES
from .bounds import POP

EPISODES = ('2008Q2', '2022Q2', '2022Q3', '2022Q4', '2023Q1')


def printed(x):
    q = F(x)
    return str((D(q.numerator) / q.denominator).quantize(D('.01'), rounding=ROUND_HALF_UP))


def keep(row, fields):
    return {k: row[k] for k in fields.split()}


def exhibits(data):
    main = [r for r in data['transitions'] if (r['pi'], r['growth'], r['panel']) == (3, 1, 'exact')]
    idx = {(r['t'], r['rule']): r for r in main if not r['drop14']}
    cov = data['coverage']
    total = dict(t='All', u='All', year='2000-2027', **{k: sum(x[k] for x in cov) for k in FILTERS})
    t1 = [total] + [r for r in cov if r['t'] in EPISODES]
    checks = data['diagnostics']
    t2 = []
    for model, rule in [('independent', 'exact')] + [('free', k) for k in RULES]:
        sub = [x for x in checks if (x['model'], x['rule']) == (model, rule)]
        assert len(sub) == 111
        a, b = (sum(x[k] for x in sub) for k in ('rises', 'falls'))
        c, d = sum(x['lower'] > 0 for x in sub), sum(x['upper'] < 0 for x in sub)
        t2.append(
            dict(
                model=model,
                rule=rule,
                pair_up=a,
                pair_down=b,
                pair_total=a + b,
                mean_up=c,
                mean_down=d,
                mean_total=c + d,
            )
        )
    stats = {
        (r['rule'], r['drop14'], r['panel']): r
        for r in data['summary']
        if (r['pi'], r['growth'], r['sample']) == (3, 1, 'all')
    }
    t3 = []
    for drop in (0, 1):
        for rule in RULES:
            r = stats[rule, drop, 'exact']
            narrower = sum(
                x['fixed_hi'] - x['fixed_lo'] < x['free_hi'] - x['free_lo']
                for x in main
                if (x['drop14'], x['rule']) == (drop, rule)
            )
            t3.append(
                dict(
                    drop14=drop,
                    rule=rule,
                    free_width=printed(r['free_width']),
                    fixed_width=printed(r['fixed_width']),
                    narrower=narrower,
                    free_strict=r['free_up'] + r['free_down'],
                    fixed_strict=r['fixed_up'] + r['fixed_down'],
                )
            )
    t4 = [
        keep(idx[t, 'digits'], 't u year n fixed_lo fixed_hi free_lo free_hi status0 delta0')
        for t in EPISODES
    ]
    t5 = []
    for x in checks:
        if x['t'] in EPISODES[1:4] and x['rule'] in ('digits', 'half'):
            r = idx[x['t'], x['rule']]
            assert (r['free_lo'], r['free_hi']) == (x['lower'], x['upper'])
            t5.append(dict(**keep(x, 't u rule'), n=r['n'], **keep(x, 'rises falls lower upper')))
    t6 = []
    for panel in POP:
        r = stats['digits', 0, panel]
        t6.append(
            dict(
                **keep(r, 'panel N free_up fixed_up free_gt5 fixed_gt5 free_gt10 fixed_gt10'),
                free_width=printed(r['free_width']),
                fixed_width=printed(r['fixed_width']),
            )
        )
    t7 = []
    for pi in (2.5, 3.0, 3.5):
        cells = [r for r in data['common'] if (r['t'], r['pi']) == ('2022Q3', pi)]
        assert [r['growth'] for r in cells] == [0, 0.5, 1]
        t7.append(
            dict(pi=pi, **{f"growth_lt_{r['growth']}": printed(r['min_lower']) for r in cells})
        )
    f1 = []
    for t in ('2008Q2', '2022Q3', '2023Q1'):
        (a,) = [x for x in checks if x['t'] == t and x['model'] == 'independent']
        assert a['lower'] == a['upper']
        f1.append(
            dict(**keep(idx[t, 'digits'], 't u year n free_lo free_hi'), independent=a['lower'])
        )
    f2 = []
    for t, limit in [('2008Q2', F(1, 10)), ('2022Q4', F(20))]:
        path = [x for x in data['paths'] if x['t'] == t]
        for a, b in zip(path, path[1:]):
            d, e = a['delta'], b['delta']
            f2.append(keep(a, 't u year rule delta lower critical'))
            if e >= limit:
                z = a['lower'] + (b['lower'] - a['lower']) * (limit - d) / (e - d)
                f2.append(
                    dict(**keep(a, 't u year rule'), delta=limit, lower=z, critical=a['critical'])
                )
                break
    tabs = [t1, t2, t3, t4, t5, t6, t7]
    assert list(map(len, tabs)) == [6, 4, 6, 5, 6, 3, 3]
    return {
        **{f'table_{i:02}': rows for i, rows in enumerate(tabs, 1)},
        'figure_01': f1,
        'figure_02': f2,
    }
