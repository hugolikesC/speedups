"""Replay seconds for balanced dash and pass presets.

Use one-based route and target counts r, t. The four application rules
are the warm-up, the solo budget and the two ratio limits, in that order.
Summing over routes first puts the cheaper dash time in the only budget
denominator. It lies in 3..5, strictly below the pass time in 6..9.
"""

from math import gcd


def _edge(n, u, v, stride, change, dash, throw, combo):
    """48 times the cost up to a route limit m on an arithmetic progression.

    Consecutive (t,m) pairs differ by (stride,change). The endpoint sums
    u and v give means u/2 and v/2. Twice the cost for routes 1..m is
    m*((dash+combo*t)*(m+1)+2*throw*t). About the means, odd powers of
    the centred index sum to zero and its variance is (n²-1)/12.
    """
    rate = 2*dash + combo*u
    centre = 3*v*(rate*(v+2) + 4*throw*u)
    spread = change*(rate*change + 2*stride*(2*throw + combo*(v+1)))
    return n*(centre + (n*n-1)*spread)


def _excess(n, q, dash, throw, combo):
    """Twice the cost of the strict triangle q*r < t <= n."""
    # For fixed r, t runs from q*r+1 to n. Sum the resulting cubic
    # over r=1..k. The final route contributes zero if q divides n.
    k = n // q
    s = k*(k+1)//2
    squares = s*(2*k+1)//3
    return (n*(n+1)*(throw*k + combo*s) + s*(2*dash*n - q*throw - combo*q*q*s)
            - q*(2*dash + combo + q*throw)*squares)


def solve(width, height, rules, c, cubic, fourth):
    """Sum the drill costs with at most five budget progressions."""
    if not width or not height:
        return 0
    minimum, timed, routes, targets = rules
    warm = 2 - minimum[2]
    dash, throw, spare = timed
    budget = spare + dash + throw
    p, q = -routes[1], -targets[0]
    combo = c[4]

    # Project max(warm-t, t/q) <= r <= min(width, p*t, (budget-throw*t)/dash).
    # Inside this projection the last excluded route never exceeds the
    # last permitted one, even in a column containing no integer route.
    first = max(warm - width, (warm+p)//(p+1))
    last = min(height, q*width, (budget-dash*warm)//(throw-dash),
               q*budget//(q*throw+dash))
    if last - first < 6:
        twice = 0
        for t in range(first, last+1):
            lo = max(warm-1-t, (t-1)//q)
            hi = min(width, p*t, (budget-throw*t)//dash)
            twice += (hi-lo)*(2*throw*t + (dash+combo*t)*(hi+lo+1))
        return twice // 2

    # Subtract the prefix below the lower edge. Warm-up dominates at
    # first, then the target ratio excludes a difference of two triangles.
    total = 0
    split = min(last, q*warm//(q+1))
    if split >= first:
        u = first + split
        total -= _edge(split-first+1, u, 2*(warm-1)-u, 1, -1, dash, throw, combo)
    else:
        split = first - 1
    if split < last:
        total -= 24*(_excess(last, q, dash, throw, combo)
                     - _excess(split, q, dash, throw, combo))

    # The upper edge rises along r=p*t, may hit the list size, then falls
    # along the budget. Either of the first two intervals can be absent.
    stop = min(last, width//p, budget//(dash*p+throw))
    if stop >= first:
        u = first + stop
        total += _edge(stop-first+1, u, p*u, 1, p, dash, throw, combo)
        first = stop + 1
    stop = min(last, (budget-dash*width)//throw)
    if stop >= first:
        u = first + stop
        total += 12*(stop-first+1)*width*((2*dash+combo*u)*(width+1) + 2*throw*u)
        first = stop + 1

    if first > last:
        return total // 48
    # Advancing by dash targets lowers the integer budget limit by exactly
    # throw routes. Use the shortest such stride, independent of list size.
    factor = gcd(dash, throw)
    stride, change = dash//factor, -(throw//factor)
    if last-first < stride:
        # Each residue class has at most one target count.
        for t in range(first, last+1):
            m = (budget-throw*t)//dash
            total += 24*m*((dash+combo*t)*(m+1) + 2*throw*t)
    else:
        for t in range(first, first+stride):
            steps = (last-t)//stride
            u = 2*t + steps*stride
            v = 2*((budget-throw*t)//dash) + steps*change
            total += _edge(steps+1, u, v, stride, change, dash, throw, combo)
    return total // 48
