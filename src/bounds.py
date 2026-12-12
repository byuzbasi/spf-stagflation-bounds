"""Sharp bounds, independent arithmetic checks and stability paths in percentage points."""

from collections import Counter, defaultdict
from decimal import Decimal as D
from fractions import Fraction as F
from statistics import mean
from itertools import product
from functools import lru_cache
from .survey import TS

STRICT = {'up', 'down'}
POP = ('exact', 'valid', 'reported')
EVENTS = list(product((25, 30, 35), (0, 5, 10)))  # units of 0.1 percent
MAIN = (30, 10)
KEYS = ('free_lo', 'free_hi', 'h_lo', 'h_hi', 'fixed_lo', 'fixed_hi')


def direct(row, rule, first, last):
    # Independent check from raw decimals, counting masses inside and outside the event.
    prec = max(
        (
            len(str(v).split('.')[1])
            if '.' in str(v) and 'E' not in str(v)
            else max(0, -v.as_tuple().exponent)
        )
        for v in row
    )
    d = {'exact': D(0), 'digits': D('0.5') * (D(10) ** (-prec)), 'half': D('0.5')}[rule]

    def bounds(part):
        return sum(max(D(0), v - d) for v in part), sum(min(D(100), v + d) for v in part)

    l, u = bounds(row[first:last])
    c, h = bounds(row[:first] + row[last:])
    return max(l, 100 - h), min(u, 100 - c)


def extreme(row, inside, rule, maximum):
    # Fill from the bottom of each admissible interval, putting the desired set first or last.
    d = max(0, -min(x.as_tuple().exponent for x in row))
    eps = dict(exact=D(0), digits=D(5).scaleb(-d - 1), half=D('0.5'))[rule]
    x = [max(D(0), a - eps) for a in row]
    spare = 100 - sum(x)
    for i in sorted(range(len(row)), key=lambda i: (i in inside) != maximum):
        delta = min(spare, min(100, row[i] + eps) - x[i])
        x[i] += delta
        spare -= delta
        if not spare:
            break
    assert (
        spare == 0
        and sum(x) == 100
        and all(abs(v - a) <= eps and 0 <= v <= 100 for v, a in zip(x, row))
    )
    return sum((x[i] for i in inside), D(0))


@lru_cache(None)
def witness(x, y):
    """Verify the two extreme couplings on a common two-dimensional grid."""
    a, b = x
    c, d = y
    M = min(x)
    W = max(D(0), c + d - 100)

    def K(u, v, q):
        return max(D(0), u + v - 100, q + min(0, u - a) + min(0, v - b))

    h = K(c, d, M) - W
    assert 0 <= h <= 50 and M - h >= max(0, a + b - 100)
    X = sorted(set([0, a, c, 100]))
    Y = sorted(set([0, b, d, 100]))
    grids = []
    for q in (M, M - h):
        t = {(i, j): K(i, j, q) for i, j in product(X, Y)}
        assert t[a, b] == q and t[c, d] == W + q - (M - h)
        assert all(t[i, 0] == 0 and t[i, 100] == i for i in X)
        assert all(t[0, j] == 0 and t[100, j] == j for j in Y)
        for i, I in zip(X, X[1:]):
            for j, J in zip(Y, Y[1:]):
                assert t[I, J] + t[i, j] >= t[i, J] + t[I, j]
        grids.append(t)
    assert max(abs(grids[0][k] - grids[1][k]) for k in grids[0]) == h
    return W - M, h


def sign(l, u):
    assert l <= u
    if l > 0:
        return "up"
    if u < 0:
        return "down"
    if l == u:
        return "flat"
    return "nonnegative" if l == 0 else "nonpositive" if u == 0 else "both"


def side(x, y):
    """Return the unrestricted lower endpoint and its fixed-copula increment."""
    a = max(0, sum(y) - 100) - min(x)
    h = max(0, -sum(max(0, i - j) for i, j in zip(x, y)) - a)
    assert 0 <= h <= 50
    return D(a), D(h)


def path_for(sub):
    """Trace both endpoints at every hinge, ending at unrestricted dependence."""
    n = len(sub)
    x = sum(F(r['fixed_lo']) for r in sub)
    y = sum(F(r['fixed_hi']) for r in sub)
    a, b = [Counter(F(r[k]) for r in sub if r[k] > 0) for k in ('h_lo', 'h_hi')]
    lsum, usum = sum(a.values()), sum(b.values())
    out = [(F(0), x / n, y / n)]
    for d in sorted(set(a) | set(b) | {F(50)}):
        length = d - out[-1][0]
        x -= lsum * length
        y += usum * length
        assert x <= y and 0 < d <= 50
        out.append((d, x / n, y / n))
        lsum -= a[d]
        usum -= b[d]
    assert lsum == usum == 0
    assert out[-1][1:] == tuple(mean(F(r[k]) for r in sub) for k in ('free_lo', 'free_hi'))
    return out


def crossing(path):
    start = sign(*path[0][1:])
    if start not in STRICT:
        return 'initial', F(0)
    if sign(*path[-1][1:]) in STRICT:
        return 'robust', None
    j = 1 if start == 'up' else 2
    for a, b in zip(path, path[1:]):
        if b[1] <= 0 <= b[2]:
            d = a[0] + a[j] * (b[0] - a[0]) / (a[j] - b[j])
            assert a[0] < d <= b[0] and (b[0] - d) * a[j] + (d - a[0]) * b[j] == 0
            return 'finite', d
    raise AssertionError('no crossing')


@lru_cache(None)
def tails(vals, rule, l, r, end, audit):
    # Cache on literal decimal representations, including trailing zeros.
    v = tuple(map(D, vals))
    low = range(l, len(v)) if end else range(l)
    high = range(r, len(v)) if end else range(r)
    lo = direct(v, rule, low.start, low.stop)[0]
    hi = direct(v, rule, high.start, high.stop)[1]
    if audit:
        assert lo == extreme(v, low, rule, False) and hi == extreme(v, high, rule, True)
    assert 0 <= lo <= hi <= 100
    return lo, hi


def person(x, y, audit):
    """Evaluate one matched pair, reversing the comparison for upper bounds."""
    (p, q), (r, s) = x, y
    a, h = side(q, r)
    b, k = side(s, p)
    if audit:
        assert witness(q, r) == (a, h) and witness(s, p) == (b, k)
    assert -100 <= a <= a + h <= -b - k <= -b <= 100
    assert (a > 0) == (a + h > 0) and (b > 0) == (b + k > 0)
    return dict(zip(KEYS, (a, -b, h, k, a + h, -b - k), strict=True))


def project(a, b, n, m):
    """Permit any revision in [-100, 100] for each of m additional pairs."""
    return (a - 100 * m) / (n + m), (b + 100 * m) / (n + m)


def decisions(sub, counts, meta):
    """Use exact rational comparisons for strict decisions and critical drifts."""
    n = len(sub)
    sums = [F(sum(r[v] for r in sub)) for v in ('fixed_lo', 'fixed_hi', 'free_lo', 'free_hi')]
    path = None
    for pop, N in counts.items():
        m = N - n
        assert 0 <= m and n > 0
        l, u = project(*sums[:2], n, m)
        a, b = project(*sums[2:], n, m)
        assert -100 <= a <= l <= u <= b <= 100
        row = dict(
            **meta,
            panel=pop,
            n=n,
            extra=m,
            N=N,
            fixed_lo=l,
            fixed_hi=u,
            free_lo=a,
            free_hi=b,
            fixed_sign=sign(l, u),
            free_sign=sign(a, b)
        )
        for c in (0, 5, 10):
            for state, lo in [('fixed', l), ('free', a)]:
                row[state + '_gt' + str(c)] = int(lo > c)
            # c=0 tests either strict sign. Positive cutoffs test a rise only.
            start = l > c or (c == 0 and u < 0)
            stays = a > c or (c == 0 and b < 0)
            assert not stays or start
            status, delta = ('robust', '') if stays else ('initial', '0')
            if start and not stays:
                if path is None:
                    path = path_for(sub)
                shifted = [
                    (d, (x * n - 100 * m) / N - c, (y * n + 100 * m) / N - c) for d, x, y in path
                ]
                status, z = crossing(shifted)
                assert status == 'finite'
                # Re-evaluate the original hinge functions at the exact root.
                lower = l > c
                base = sums[2] - 100 * m if lower else -sums[3] - 100 * m
                shift = sum(max(0, F(r['h_lo' if lower else 'h_hi']) - z) for r in sub)
                assert (base + shift) / N == c
                delta = str(z)
            row['status' + str(c)], row['delta' + str(c)] = status, delta
        yield row


def aggregate(rows):
    """Give every transition equal weight within a scenario and time window."""
    groups = defaultdict(list)
    fields = ('pi', 'growth', 'rule', 'drop14', 'panel')
    for r in rows:
        groups[tuple(r[k] for k in fields)].append(r)
    assert len(groups) == 162
    for tags, block in groups.items():
        assert [r['t'] for r in block] == TS[:-1]
        for sample, sub in [
            ('all', block),
            ('outside', [r for r in block if r['clean'] == '1']),
            ('old', [r for r in block if r['u'] < '2024Q4']),
            ('new', [r for r in block if r['u'] >= '2024Q4']),
        ]:
            assert len(sub) == dict(all=111, outside=102, old=102, new=9)[sample]
            z = dict(
                zip(fields, tags),
                sample=sample,
                transitions=len(sub),
                n=sum(r['n'] for r in sub),
                N=sum(r['N'] for r in sub),
            )
            for state in ('fixed', 'free'):
                c = Counter(r[state + '_sign'] for r in sub)
                for d in ('up', 'down', 'both'):
                    z[state + '_' + d] = c[d]
                for cutoff in ('gt5', 'gt10'):
                    z[state + '_' + cutoff] = sum(r[state + '_' + cutoff] for r in sub)
                z[state + '_width'] = mean(r[state + '_hi'] - r[state + '_lo'] for r in sub)
            for cutoff in ('0', '5', '10'):
                z['finite' + cutoff] = sum(r['status' + cutoff] == 'finite' for r in sub)
            yield z
