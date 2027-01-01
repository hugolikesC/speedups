"""Audit-walk totals for floor, freight and minimum-slot constraints.

The shape needs at most two cubic floor sums. Stock limits and the
minimum-slot diagonal contribute only closed polynomial expressions.
"""


def _triangle(first, required, approach, wide, narrow):
    """Six times the cost of x>=first, y>=0, x+y<required."""
    # For s=(x-first)+y there are s+1 choices, with y from 0 to s.
    # Their cost is approach*(first+s) + wide*(first+s)^2
    # + (narrow-wide)*y^2. Sum those layers for 0 <= s < n.
    n = required-first
    return n*(n+1)//2 * (6*first*(approach+wide*first)
                         + (n-1)*(4*approach+wide*(8*first-2)+(2*wide+narrow)*n))


def _slant(start, stop, u, v, budget, approach, wide, narrow, cubic):
    """Six times the sum under u*x+v*y<=budget, starting at y=0."""
    # At fixed x the column has t = floor((budget-u*x)/v)+1 entries.
    # With L = approach*x + wide*x^2 and D = approach + 2*wide*x,
    # six times its cost is t*(6*L+(t-1)*(3*D+narrow*(2*t-1))).
    n = stop-start
    # A two-to-one case width can make the floor edge integral.
    # Freight has u<v. Here wide=2*narrow and t=limit+1-2*x.
    # Substitute x=(limit+1-t)/2 in the column formula above.
    # The t values are symmetric about m with variance (n²-1)/3.
    if u == 2*v:
        limit = budget//v
        m = limit+2-start-stop
        return n*(3*limit*(approach+narrow*limit)*m
                  - narrow*(m-1)*(m*(m-2)+n*n-1))

    b = budget-u*start+v
    low = start*(approach+wide*start)
    step = approach+2*wide*start
    if n <= 3:
        t = b//v
        ans = t*(6*low+(t-1)*(3*step+narrow*(2*t-1)))
        if n >= 2:
            t = (b-u)//v
            ans += t*(6*(low+step+wide)+(t-1)*(3*(step+2*wide)+narrow*(2*t-1)))
        if n == 3:
            t = (b-2*u)//v
            ans += t*(6*(low+2*step+4*wide)+(t-1)*(3*(step+4*wide)+narrow*(2*t-1)))
        return ans
    # Substitute x=start+i to evaluate the whole segment in one call.
    weights = (0, 0, 6*low-3*step+narrow, 0, 6*(step-wide), 3*(step-narrow),
               0, 6*wide, 6*wide, 2*narrow)
    return cubic(n, -u, b, v, weights)


def solve(width, height, rules, c, cubic, fourth):
    """Use two decreasing budget lines and an integral lower boundary."""
    if not width or not height:
        return 0
    (a, b, floor), (p, q, freight), slots = rules
    required = -slots[2]
    approach, wide, narrow = c[1], c[3], c[5]
    stock = height-1
    if width == 1 or height == 1:
        # Just one kind of case. Sum its linear and square terms.
        if width == 1:
            last = min(stock, freight//q)
            side = narrow
        else:
            last = min(width-1, floor//a)
            side = wide
        if last < required:
            return 0
        n = last-required+1
        s = last+required
        return n*(6*approach*s+side*(3*s*s+n*n-1))//12

    # The generated rates obey a>b and p<q. Both budgets are floors
    # of the resources needed at the same fractional forecast (X,Y).
    # Integer resource usage allows us to ignore that final rounding.
    # At y=0 the floor bound X+(b/a)*Y is tighter than freight.
    # Conversely at y=stock >= Y, freight is tighter.
    #
    # The lowest admissible y is max(0,required-x), an integer.
    # Fit both terms independently under each budget and under stock.
    # This leaves one contiguous interval of feasible columns.
    first = required-stock if required > stock else 0
    slack = freight-q*required
    if slack < 0:
        first = max(first, -(slack//(q-p)))
    # Of floor/a and (floor-b*required)/(a-b), choose the tighter
    # real bound before the integer division.
    right = floor//a if floor >= a*required else (floor-b*required)//(a-b)
    last = min(width-1, right)
    if first > last:
        return 0
    if first == last:
        low = max(0, required-first)
        high = min(stock, (floor-a*first)//b, (freight-p*first)//q)
        n, s = high-low+1, high+low
        return n*(12*first*(approach+wide*first)+6*s*(approach+2*wide*first)
                  + narrow*(3*s*s+n*n-1))//12
    stop = last+1

    # Sum all rows starting at zero. The upper limit changes from
    # stock to freight to floor. Ties may go to the earlier segment.
    cap = min(stop, max(first, (freight-q*stock)//p+1))
    cut = min(stop, max(cap, (q*floor-b*freight)//(q*a-b*p)+1))
    ans = 0
    if first < cap:
        # Rectangular prefix via the first two moments of x and y.
        n, s = cap-first, cap+first-1
        ans = n*height*(wide*(3*s*s+n*n-1)
                        + 6*s*(approach+wide*stock)
                        + 2*stock*(3*approach+narrow*(2*stock+1)))//2
    if cap < cut:
        ans += _slant(cap, cut, p, q, freight, approach, wide, narrow, cubic)
    if cut < stop:
        ans += _slant(cut, stop, a, b, floor, approach, wide, narrow, cubic)

    # Remove plans with too few slots below the diagonal. If the grid
    # or budgets cut it short, the second triangle restores the excess.
    if first < required:
        ans -= _triangle(first, required, approach, wide, narrow)
        if stop < required:
            ans += _triangle(stop, required, approach, wide, narrow)
    return ans//6
