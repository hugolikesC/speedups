"""Exact two-benchmark schedules. Standard library, Python 3.10+.

Inputs use favorite order. The expectation bounds apply to each fixed
target, with the draw independent of the target. Use integers or Fractions.
Run python3 -B oracle.py for independent permutation and subset checks.
"""

from bisect import bisect_right
from fractions import Fraction as F
from heapq import merge
from itertools import accumulate, permutations, product
from typing import NamedTuple


class Plan(NamedTuple):
    deterministic: F
    expected: F
    order: tuple         # A deterministic witness
    tight: tuple         # Jobs certifying the expected lower bound
    deadlines: tuple     # Input to Lottery for the expected strategy


def protect(costs, alternative, alpha):
    """Hard cap on every draw. Use the favorite alone if alpha is one."""
    p, alt, a = tuple(map(F, costs)), tuple(alternative), F(alpha)
    if a < 1 or any(q <= 0 for q in p):
        raise ValueError("need alpha >= 1 and positive costs")
    seen = [False]*len(p)
    if len(alt) != len(p):
        raise ValueError("incomplete alternative")
    for i in alt:
        if type(i) is not int or not 0 <= i < len(p) or seen[i]:
            raise ValueError("invalid alternative")
        seen[i] = True
    if a == 1:
        return tuple(range(len(p)))

    def events(order, scale):
        time = F(0)
        for i in order:
            time += p[i]
            yield scale*time, i

    out = []
    for _, i in merge(events(range(len(p)), a), events(alt, a/(a-1))):
        if seen[i]:
            seen[i] = False
            out.append(i)
    return tuple(out)


def _chain(p, d, h, priority):
    """Disjoint increments of the nested sets, in executable order."""
    used = [False] * len(p)
    work = j = 0
    for i in priority:
        if used[i]:
            continue
        used[i] = True
        work += p[i]
        forced = []
        while j < len(p) and work + (0 if used[j] else p[j]) > h[j]:
            if not used[j]:
                used[j] = True
                work += p[j]
                forced.append(j)
            j += 1
        yield work / d[i], forced + [i]


def _sweep(rows):
    """Solve every prefix constraint with one pass over sorted cap times."""
    events = sorted((r, j, w) for j, (_, _, terms) in enumerate(rows) for r, w in terms)
    x = a = b = F(0)
    k = 0
    for j, (constant, slope, terms) in enumerate(rows):
        a += constant
        b += slope
        for r, w in terms:
            if r < x:
                a -= r*w
            else:
                b += w
        while a > b*x:
            x = a / b
            while k < len(events) and events[k][0] < x:
                r, source, w = events[k]
                if source <= j:
                    a -= r*w
                    b -= w
                k += 1
    return x


def _select(values, k):
    """Deterministic linear selection. The small base case has constant size."""
    if len(values) <= 25:
        return sorted(values)[k]
    centers = []
    for i in range(0, len(values), 5):
        group = sorted(values[i:i+5])
        centers.append(group[len(group)//2])
    pivot = _select(centers, len(centers)//2)
    left = [v for v in values if v < pivot]
    if k < len(left):
        return _select(left, k)
    right = [v for v in values if v > pivot]
    if k >= len(values) - len(right):
        return _select(right, k - len(values) + len(right))
    return pivot


def _value(row, x):
    a, b, terms = row
    return a - b*x - sum(w*min(r, x) for r, w in terms)


def _cross(row, lo, hi):
    """Leftmost nonpositive point, with endpoints used for dominance."""
    if _value(row, lo) <= 0:
        return lo
    if _value(row, hi) > 0:
        return hi
    a, b, terms = row
    while terms:
        z = _select([r for r, w in terms], len(terms)//2)
        need_more = _value((a, b, terms), z) > 0
        keep = []
        for r, w in terms:
            if need_more and r <= z:
                a -= r*w
            elif not need_more and r >= z:
                b += w
            else:
                keep.append((r, w))
        terms = keep
    return a / b


def _ok(rows, x):
    total = 0
    for row in rows:
        total += _value(row, x)
        if total > 0:
            return False
    return True


def _prune(rows, upper):
    """Linear arithmetic given the chain. Keep lo infeasible, hi feasible."""
    lo, hi = F(0), upper
    while len(rows) > 1:
        crossings = [_cross(rows[j], lo, hi) for j in range(1, len(rows), 2)]
        pivots = crossings + [r for _, _, terms in rows for r, w in terms]
        z = _select(pivots, len(pivots)//2)
        discard = [False] * len(rows)
        if _ok(rows, z):
            hi = z
            for j, root in enumerate(crossings):
                if root >= z:
                    discard[2*j] = True
        else:
            lo = z
            for j, root in enumerate(crossings):
                if root <= z:
                    discard[2*j+1] = True
        result = []
        a = b = F(0)
        keep = []
        for j, (constant, slope, terms) in enumerate(rows):
            a += constant
            b += slope
            for r, w in terms:
                if r <= lo:
                    a -= r*w
                elif r >= hi:
                    b += w
                else:
                    keep.append((r, w))
            if not discard[j]:
                result.append((a, b, keep))
                a = b = F(0)
                keep = []
        rows = result
    return _cross(rows[0], lo, hi)


def _inputs(costs, best):
    p, d = tuple(map(F, costs)), tuple(map(F, best))
    if len(d) != len(p) or any(x <= 0 for x in p+d):
        raise ValueError("need one positive benchmark per positive cost")
    return p, d


def solve(costs, best, alpha=1, *, linear=False, priority=None):
    """Return both exact factors. Optionally supply indices sorted by best."""
    p, d = _inputs(costs, best)
    n, alpha = len(p), F(alpha)
    if alpha < 1:
        raise ValueError("need alpha >= 1")
    if priority is None:
        priority = sorted(range(n), key=d.__getitem__)
    else:
        priority = list(priority)
        seen = [False] * n
        if len(priority) != n:
            raise ValueError("need a complete priority")
        last = 0
        for i in priority:
            if type(i) is not int or not 0 <= i < n or seen[i] or d[i] < last:
                raise ValueError("priority must be a permutation sorted by best")
            seen[i], last = True, d[i]
    if not n:
        return Plan(F(1), F(1), (), (), ())
    h = tuple(alpha*f for f in accumulate(p))
    det = work = F(0)
    rows, order = [], []
    for ratio, add in _chain(p, d, h, priority):
        det = max(det, ratio)
        order.extend(add)
        cost = F(0)
        for i in add:
            work += p[i]
            cost += work*p[i]
        rows.append((cost, F(0), [(h[i]/d[i], p[i]*d[i]) for i in add]))
    x = _prune(rows, max(h[i]/d[i] for i in order)) if linear else _sweep(rows)
    b = tuple(min(h[i], x*d[i]) for i in range(n))
    total = k = 0
    active = False
    for row in rows:
        total += _value(row, x)
        k += len(row[2])
        active |= any(r >= x for r, w in row[2])
        if active and total == 0:
            return Plan(det, x, tuple(order), tuple(order[:k]), b)
    raise ArithmeticError("missing tight lower-bound witness")


class Frontier(NamedTuple):
    """Right-continuous steps and affine pieces. Each row starts at its first entry."""
    deterministic: tuple         # (start, beta)
    expected: tuple              # (start, intercept, slope)

    def at(self, alpha):
        x = F(alpha)
        if x < 1:
            raise ValueError("need alpha >= 1")

        def row(table):
            return table[bisect_right(table, x, key=lambda a: a[0])-1]

        _, b, m = row(self.expected)
        return row(self.deterministic)[1], b + m*x


def _steps(floor, jumps):
    result = []
    for end, height in sorted(jumps, reverse=True):
        if end > 1 and height > floor:
            result.append((end, floor))
            floor = height
    result.append((F(1), floor))
    return tuple(reversed(result))


def _envelope(lines):
    out = []
    for m, b in sorted(lines, key=lambda pair: (pair[0], -pair[1])):
        if out and out[-1][2] == m:
            continue
        while out:
            start, old_b, old_m = out[-1]
            cross = (old_b-b) / (m-old_m)
            if cross > start:
                break
            out.pop()
        out.append((cross if out else F(1), b, m))
    return tuple(out)


def frontier(costs, best):
    """Both optimal factors for every alpha >= 1 in O(n^2 log n) arithmetic."""
    p, d = _inputs(costs, best)
    if not p:
        return Frontier(((F(1), F(1)),), ((F(1), F(1), F(0)),))
    ids = range(len(p))
    f = tuple(accumulate(p))
    ratio = [v/u for v, u in zip(f, d)]
    by_cap = sorted(ids, key=ratio.__getitem__)
    all_cost = sum(q*v for q, v in zip(p, f))
    required = [False]*len(p)
    jumps, lines = [], []
    floor = F(0)
    for j in sorted(ids, key=d.__getitem__):
        required[j] = True
        # On this chain only jobs in the best prefix change branch.
        # All others are priced at favorite rates until they leave.
        drop = [i for i in ids if not required[i]]
        cap = [i for i in by_cap if required[i]]
        work, g, h, k = f[-1], all_cost, all_cost, F(0)
        while drop or cap:
            if cap and (not drop or g*f[drop[-1]] <= work*(h+ratio[cap[-1]]*k)):
                i = cap.pop()
                h -= p[i]*f[i]
                k += p[i]*d[i]
            else:
                i = drop.pop()
                jumps.append((work/f[i], work/d[j]))
                g -= work*p[i]
                work -= p[i]
                h -= p[i]*f[i]
            if k > 0:
                lines.append((-h/k, g/k))
        floor = max(floor, work/d[j])
    return Frontier(_steps(floor, jumps), _envelope(lines))


class Lottery:
    """Exact finite support or one draw from a stream of independent fair bits."""

    def __init__(self, costs, deadlines):
        p, b = tuple(map(F, costs)), tuple(map(F, deadlines))
        if len(p) != len(b) or any(q <= 0 for q in p):
            raise ValueError("need a positive cost per deadline")
        a = [t - q/2 for q, t in zip(p, b)]
        self.order = tuple(sorted(range(len(p)), key=a.__getitem__))
        left = sum(p, F(0))
        target = left**2 / 2
        for i in self.order:
            cap = target / left
            if a[i] >= cap:
                break
            target -= p[i]*a[i]
            left -= p[i]
        else:
            if p:
                raise ValueError("infeasible total")
        self.mass = [F(0)]
        self.area = [F(0)]
        for i in self.order:
            self.mass.append(self.mass[-1]+p[i])
            self.area.append(self.area[-1]+p[i]*min(a[i], cap))
            if 2*self.area[-1] < self.mass[-1]**2:
                raise ValueError("infeasible prefix")

    def _event(self, l, m, r):
        P, A = self.mass, self.area
        left = (A[m]-A[l]) / (P[m]-P[l])
        right = (A[r]-A[m]) / (P[r]-P[m])
        return 2*(right-left) / (P[r]-P[l])

    def _reverse(self, cuts):
        return tuple(self.order[i] for l, r in zip(cuts, cuts[1:])
                     for i in range(r-1, l-1, -1))

    def _intervals(self):
        """Enumerate support intervals. A simple quadratic reference routine."""
        cuts = list(range(len(self.mass)))
        start = F(0)
        while start < 1:
            end, j = min(((self._event(*cuts[i-1:i+2]), i)
                          for i in range(1, len(cuts)-1)), default=(F(1), None))
            if end < start or end > 1:
                raise ArithmeticError("inconsistent meeting time")
            if end > start:
                yield start, end, self._reverse(cuts)
            if end < 1:
                del cuts[j]
            start = end

    def distribution(self):
        """Dictionary of permutation to exact rational probability."""
        out = {self.order: F(1, 2)}
        for l, r, order in self._intervals():
            out[order] = out.get(order, 0) + (r-l)/2
        return out

    def draw(self, bit):
        """Use a callback returning a fresh independent 0 or 1, e.g. lambda: rng.getrandbits(1)."""
        if bit():
            return self.order
        lo, den = 0, 1
        cuts = [0]
        for j in range(1, len(self.mass)):
            cuts.append(j)
            while len(cuts) > 2:
                at = self._event(*cuts[-3:])
                # Keep one common uniform variate in the cell [lo, lo+1) / den.
                while lo < at*den < lo+1:
                    lo, den = 2*lo + bit(), 2*den
                if at*den > lo:
                    break
                cuts.pop(-2)
        return self._reverse(cuts)


def _check(ok, message):
    if not ok:
        raise AssertionError(message)


def _completion(p, order):
    out = [0]*len(p)
    t = 0
    for i in order:
        t += p[i]
        out[i] = t
    return tuple(out)


def _brute(p, d, alpha):
    """Independent finite oracle. Enumerate n! orders and all 3^n assignments."""
    n = len(p)
    ids = range(n)
    f = tuple(accumulate(p))
    upper = tuple(alpha*t for t in f)
    det = None
    for order in permutations(ids):
        times = _completion(p, order)
        if all(t <= h for t, h in zip(times, upper)):
            cost = max(F(t, u) for t, u in zip(times, d))
            det = cost if det is None else min(det, cost)
    # Enumerate each nonempty set and each nonempty subset charged to d.
    def totals(v):
        a = [0]
        for x in v:
            a += [y+x for y in a]
        return a

    mass = totals(p)
    squares = totals(q*q for q in p)
    fav = totals(q*t for q, t in zip(p, f))
    solo = totals(q*t for q, t in zip(p, d))
    exp = F(0)
    for s in range(1, 1 << n):
        twice = mass[s]**2 + squares[s]
        u = s
        while u:
            candidate = F(twice*alpha.denominator - 2*alpha.numerator*fav[s ^ u],
                          2*alpha.denominator*solo[u])
            exp = max(exp, candidate)
            u = (u-1) & s
    return det, exp


def _verify(p, d, alpha, brute=True):
    n = len(p)
    ids = list(range(n))
    plan = solve(p, d, alpha)
    priority = sorted(ids, key=d.__getitem__)
    _check(plan == solve(p, d, alpha, linear=True, priority=priority), "linear vs sweep")
    det, exp, order, tight, b = plan
    if brute:
        _check((det, exp) == _brute(p, d, alpha), ("exhaustive", p, d, alpha))
    h = tuple(alpha*t for t in accumulate(p))
    _check(sorted(order) == ids, "deterministic order")
    if alpha == 1:
        _check(det == exp == max(F(x, y) for x, y in zip(h, d)), "forced favorite")
        _check(protect(p, reversed(ids), alpha) == tuple(ids), "hard favorite")
    c = _completion(p, order)
    _check(all(c[i] <= min(h[i], det*d[i]) for i in ids), "deterministic deadlines")
    _check(b == tuple(min(t, exp*u) for t, u in zip(h, d)), "expected deadlines")
    _check(len(set(tight)) == len(tight) and any(exp*d[i] <= h[i] for i in tight), "slope")
    _check(2*sum(p[i]*b[i] for i in tight) ==
           sum(p[i] for i in tight)**2 + sum(p[i]**2 for i in tight), "tight lower bound")
    lottery = Lottery(p, b)
    dist = lottery.distribution()
    _check(len(dist) <= n and sum(dist.values()) == 1, "lottery support")
    means = [0]*n
    for perm, weight in dist.items():
        _check(weight > 0 and sorted(perm) == ids, "lottery permutation")
        times = _completion(p, perm)
        for i, t in enumerate(times):
            means[i] += weight*t
        if alpha > 1:
            protected = protect(p, perm, alpha)
            _check(sorted(protected) == ids, "protected order")
            safe = _completion(p, protected)
            _check(all(v <= a and (alpha-1)*v <= alpha*t
                       for v, a, t in zip(safe, h, times)), "pathwise protection")
    _check(all(t <= limit for t, limit in zip(means, b)), "mean completion")
    _check(lottery.draw(lambda: 1) == lottery.order, "forward draw")
    for l, r, reverse in lottery._intervals():
        # Feed a dyadic strictly inside this interval to the one-pass sampler.
        den = 1
        while den*(r-l) <= 1:
            den *= 2
        bits = iter('0' + format(int(l*den)+1, '0%db' % (den.bit_length()-1)))
        _check(lottery.draw(lambda: int(next(bits, '0'))) == reverse, "interval draw")
    return det, exp


def _whole_curve(p, d):
    """Independent finite certificates on the entire real half-line."""
    curve = frontier(p, d)
    f = tuple(accumulate(p))
    points = []
    ids = range(len(p))
    for order in permutations(ids):
        c = _completion(p, order)
        points.append((max(F(t, u) for t, u in zip(c, f)),
                       max(F(t, u) for t, u in zip(c, d))))
    steps = []
    for t, height in sorted(points):
        if not steps or height < steps[-1][1]:
            steps.append((t, height))
    _check(tuple(steps) == curve.deterministic, "all deterministic jumps")

    # Independently list all globally valid affine lower bounds. Check
    # support, continuity, and dominance at every vertex and on the tail.
    lines = set()
    for labels in product(range(3), repeat=len(p)):
        if 2 not in labels:
            continue
        s = [i for i in ids if labels[i]]
        g = sum(p[i]*p[j] for i in s for j in s if i <= j)
        a = sum(p[i]*f[i] for i in s if labels[i] == 1)
        b = sum(p[i]*d[i] for i in s if labels[i] == 2)
        lines.add((F(g, b), F(-a, b)))
    _check(curve.expected[0][0] == 1 and curve.expected[-1][2] == 0, "curve endpoints")
    for j, (x, b, m) in enumerate(curve.expected):
        if j:
            t, b0, m0 = curve.expected[j-1]
            _check(t < x and m0 < m and b0+m0*x == b+m*x, "intersection")
        _check((b, m) in lines and b+m*x == max(u+v*x for u, v in lines), "all lines")
    return curve


def _quadratic(m, r):
    # Two swapped chains, scaled to integers.
    radix = 8*m
    p = [radix**r]*m + [1] + [(radix-1)*radix**k for k in range(r-1)]
    d = list(accumulate(p[:m])) + list(accumulate(p[m:]))
    c = frontier(p, d)
    _check(len(c.expected) == len(c.deterministic) == m*r+1, "quadratic size")
    v = 0
    for j in range(m, m+r):
        y = d[j]
        v += p[j]*y
        for i in range(1, m+1):
            x = i*p[0]
            h = F(2*y, (2*i+1)*p[0])
            u = x*(x+p[0])//2
            _check(c.at(1+h)[1] == 1+(x*y-h*u)/v, "active line")
    return len(c.expected)


def _bounded(m):
    """The second two-order construction has durations no larger than m."""
    a = [m]*m + [1]*m
    b = [2*j-1 for j in range(1, m//16+1)]
    c = frontier(a+b, list(accumulate(a))+list(accumulate(b)))
    targets = {1+F(j*j, m*m+i) for i in range(1, m+1) for j in range(1, len(b)+1)}
    _check(len(targets) == m*len(b), "distinct cuts")
    for segments in c:
        _check(targets <= {row[0] for row in segments}, "bounded-cost cuts")
    return len(targets)


def main():
    _check(solve([], []) == Plan(1, 1, (), (), ()), "empty universe")
    _check(Lottery([], []).distribution() == {(): 1}, "empty order")
    flat = (F(3), F(0), [(F(1), F(1)), (F(2), F(1))])
    _check(_cross(flat, F(0), F(8)) == 2, "first point on plateau")
    for invalid in (lambda: solve((1,), (0,)),
                    lambda: solve((1,), (1,), F(1, 2)),
                    lambda: solve((1, 2), (1, 3), priority=(1, 0)),
                    lambda: protect((1, 2), (1, 1), F(5, 4)),
                    lambda: frontier((1,), ())):
        try:
            invalid()
        except ValueError:
            pass
        else:
            raise AssertionError("accepted invalid parameters")
    for b in [(1, 1), (0, 4), (F(3, 4), 10)]:
        try:
            Lottery((1, 1), b)
        except ValueError:
            pass
        else:
            raise AssertionError(("accepted infeasible deadlines", b))

    cases = curves = 0
    for n in range(1, 5):
        for p in product((1, 2), repeat=n):
            f = tuple(accumulate(p))
            for second in permutations(range(n)):
                d = tuple(map(min, f, _completion(p, second)))
                curve = _whole_curve(p, d)
                curves += 1
                for a in (F(1), F(5, 4), F(3, 2), F(2)):
                    _check(curve.at(a) == _verify(p, d, a), "curve query")
                    cases += 1

    # Added portfolios, rational durations, ties, and the endpoint examples.
    for p in [(1, 2, 3, 1, 4), (3, 1, 5, 2, 1, 6), (F(1, 3), F(1, 2), F(1, 5))]:
        for a in (F(1), F(11, 10), F(4, 3), F(3)):
            _verify(p, p, a)
            cases += 1
    _check(_verify((2, 1), (2, 1), F(5, 4))[0] == 3, "strict deterministic cut")
    _check(_verify((2, 1), (2, 1), F(3, 2))[0] == F(3, 2), "equality allowed")
    _check(_verify((1, 100, 1), (1, 101, 1), F(5, 4))[1] == F(7, 4), "endpoint gap")
    cases += 3
    triple = _whole_curve((1, 1, 1), (1, 1, 1))
    _check(triple.at(F(6, 5)) == (3, F(12, 5)), "simultaneous deadlines")
    curves += 1

    # Exercise selection above its constant-size base case. No factorial oracle here.
    large = 0
    for n in (33, 64):
        p = [1+(i*i+3*i+5) % 13 for i in range(n)]
        orders = [range(n), reversed(range(n)), sorted(range(n), key=lambda i: i % 7)]
        d = tuple(map(min, *(_completion(p, q) for q in orders)))
        for a in (F(1), F(8, 7), F(3, 2), F(4)):
            _verify(p, d, a, brute=False)
            large += 1
    print(f"Passed {cases} exhaustive instances and {large} larger certificate checks.")
    print(f"Certified {curves} complete frontiers. Each 16-job example curve has {_quadratic(8, 8)} pieces.")
    print(f"Verified {_bounded(32)} shared breakpoints with 66 jobs and durations at most 32.")
    print("Favorite A,B,C and rival C,B,A with costs 1,100,1 and alpha=5/4")
    plan = solve((1, 100, 1), (1, 101, 1), F(5, 4))
    print(f"Deterministic beta {plan.deterministic}, expected beta {plan.expected}.")
    for perm, weight in Lottery((1, 100, 1), plan.deadlines).distribution().items():
        print(''.join('ABC'[i] for i in perm), weight)


if __name__ == "__main__":
    main()
