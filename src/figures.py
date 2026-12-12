"""Two scalable drawings of the paper's coordinates, without a plotting dependency."""

from fractions import Fraction

TEAL = '#00766f'
INK = '#142f39'
WARM = '#ad421d'
GREY = '#50686e'


def label(x, y, s, size=16, anchor='start', color=INK):
    return f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" text-anchor="{anchor}" fill="{color}">{s}</text>'


def line(x, y, u, v, color='#d5e0df', width=1):
    return f'<line x1="{x:.2f}" y1="{y:.2f}" x2="{u:.2f}" y2="{v:.2f}" stroke="{color}" stroke-width="{width}"/>'


def frame(title, parts):
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 980 452" font-family="Arial,sans-serif">'
        f'<title>{title}</title><rect width="980" height="452" fill="#fff"/>'
        + label(34, 49, title, 26)
        + '\n'.join(parts)
        + label(
            34,
            427,
            'Source · ECB SPF, author calculations. Selected survey transitions.',
            14,
            color=GREY,
        )
        + '</svg>\n'
    ).encode()


def ranges(rows):
    def X(x):
        return 454 + 7.15 * float(x)

    items = [
        label(34, 96, 'Survey rounds'),
        label(244, 96, 'Target', anchor='middle'),
        label(342, 96, 'Mean change in joint risk (percentage points)'),
    ]
    for v in range(-20, 61, 20):
        items += [
            line(X(v), 116, X(v), 300, GREY if v == 0 else '#d5e0df'),
            label(X(v), 329, v, 15, 'middle'),
        ]
    for i, r in enumerate(rows):
        y = 144 + i * 64
        a, b, c = [X(r[k]) for k in ('free_lo', 'free_hi', 'independent')]
        items += [
            label(34, y + 5, r['t'] + ' → ' + r['u']),
            label(244, y + 5, r['year'], 16, 'middle'),
            line(a, y, b, y, TEAL, 5),
            line(a, y - 9, a, y + 9, TEAL, 3),
            line(b, y - 9, b, y + 9, TEAL, 3),
            f'<circle cx="{c:.2f}" cy="{y}" r="7" stroke="white" stroke-width="2" fill="{WARM}"/>',
        ]
    items += [
        line(34, 379, 68, 379, TEAL, 5),
        label(82, 384, 'Free dependence, precision allowance'),
        label(504, 384, '●   Independence, reported masses', color=WARM),
    ]
    return frame('01   Mean revisions and the independence benchmark', items)


def sensitivity(rows):
    items = [label(34, 86, 'Lower endpoint of the mean change (percentage points)', 16, color=GREY)]
    for j, (t, limit, lo, hi, ticks) in enumerate(
        [
            ('2008Q2', 0.1, -0.05, 0.028, [-0.04, -0.02, 0, 0.02]),
            ('2022Q4', 20, -0.46, 1.32, [-0.3, 0, 0.3, 0.6, 0.9, 1.2]),
        ]
    ):
        points = [x for x in rows if x['t'] == t]
        x0 = 92 + 464 * j

        def X(v):
            return x0 + 370 * float(v) / limit

        def Y(v):
            return 320 - 162 * (float(v) - lo) / (hi - lo)

        root = float(Fraction(points[0]['critical']))
        name = ['2008Q2 → 2008Q3   ·   Precision', '2022Q4 → 2023Q1   ·   Uniform'][j]
        items += [label(x0, 130, name, 18)]
        for y in ticks:
            items += [
                label(x0 - 14, Y(y) + 5, y, 14, 'end'),
                line(x0, Y(y), x0 + 370, Y(y), GREY if not y else '#d5e0df'),
            ]
        items += [line(x0, 320, x0 + 370, 320), line(X(root), Y(0), X(root), 320, WARM)]
        for v in range(5):
            items.append(label(X(limit * v / 4), 346, f'{limit*v/4:g}', 14, 'middle'))
        for a, b in zip(points, points[1:]):
            items.append(line(X(a['delta']), Y(a['lower']), X(b['delta']), Y(b['lower']), TEAL, 4))
        items += [
            f'<circle cx="{X(root):.2f}" cy="{Y(0):.2f}" r="6" fill="{WARM}"/>',
            label(X(root) + 10, Y(0) - 10, f'{root:.5g}', 16, color=WARM),
        ]
    items.append(
        label(
            490,
            389,
            'Maximum change in dependence (percentage points)   ·   Dots mark the first allowance admitting zero.',
            16,
            'middle',
        )
    )
    return frame('02   How much dependence drift removes a strict rise?', items)
