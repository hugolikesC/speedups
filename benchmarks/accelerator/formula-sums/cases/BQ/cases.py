"""Six lattice rectangles with two corners trimmed from each."""


def _tips(n, h, low, depth):
    # Scan ticks start at five and increase by three per column and
    # two per row. A missing tip of depth d contains d*(d+1)/2 cells.
    # The sum of either local coordinate is (d-1)*d*(d+1)/6 there.
    source = ("sum(5 + 3*x + 2*y for x in range(n) for y in range(h) "
              "if x + y >= low and x + y < high)")
    params = dict(n=n, h=h, low=low, high=n+h-1-depth)
    last = 3*n+2*h
    whole = n*h*(5+last)//2
    near = 5*low*(low+1)*(low+2)//6
    far = depth*(depth+1)*(3*last-5*(depth-1))//6
    return "Unequal tips of a scan grid", source, params, whole-near-far


def _notches(n, depth):
    # Count rectangles ending at each retained cell. Reflecting y across
    # the middle pairs the two missing corners. Each pair contributes
    # (x+1)*(h+1), and column x loses depth-x pairs up to the notch.
    h = 2*depth
    source = ("sum((x+1)*(y+1) for x in range(n) for y in range(h) "
              "if x + y >= depth and y + depth < x + h)")
    params = dict(n=n, h=h, depth=depth)
    whole = n*(n+1)*h*(h+1)//4
    lost = (h+1)*depth*(depth+1)*(depth+2)//6
    return "Mirrored notches empty the first column", source, params, whole-lost


def _skew(n, gap):
    # Signed third moment of the coordinate difference in cells cubed.
    # Swapping coordinates cancels every term except x-y = -gap.
    source = ("sum((x-y)**3 for x in range(n) for y in range(h) "
              "if x < y + gap and y - gap <= x)")
    params = dict(n=n, h=n, gap=gap)
    return "One strict edge leaves a negative diagonal", source, params, -(n-gap)*gap**3


def _quota(n, h, quota, m):
    # The two cuts bound the imbalance of a fixed odd allocation.
    # All differences are odd. Both signs of 1,3,...,2m-1 fit, and
    # the positive odd squares sum to m*(4*m*m-1)/3.
    source = ("sum((x+y+1)*(x-y)**2 for x in range(n) for y in range(h) "
              "if x == quota - y and y <= x + gap and x <= y + gap)")
    params = dict(n=n, h=h, quota=quota, gap=2*m)
    want = (quota+1)*2*m*(4*m*m-1)//3
    return "Odd offsets on a fixed allocation", source, params, want


def _pitch(n, h, k):
    # Travel costs two ticks across and three down, plus one to start.
    # In the missing triangle 2*x+3*y < 6*k, rows 2*j and 2*j+1
    # have 3*(k-j) and 3*(k-j)-1 entries. Their total is k*(3*k+2).
    # Reflection pairs retained costs to the same sum span+2.
    span = 2*(n-1)+3*(h-1)
    source = ("sum(1 + 2*x + 3*y for x in range(n) for y in range(h) "
              "if 3*y >= low - 2*x and 2*x <= high - 3*y)")
    params = dict(n=n, h=h, low=6*k, high=span-6*k)
    want = (n*h-2*k*(3*k+2))*(span+2)//2
    return "Reflected cuts at unequal travel rates", source, params, want


def _slivers(n, h, trim, scale):
    # Each cell offers an ordered pair of distinct labels out of x+2,
    # with y+1 finishes. The first cut loses y=0,1 at x=0 because
    # the gain misses by one. The second loses the top trim cells
    # there. At every x >= 1 both inequalities hold.
    source = ("sum((x+1)*(x+2)*(y+1) for x in range(n) for y in range(h) "
              "if scale*x + minor*y >= scale and scale*x + last >= y + trim)")
    params = dict(n=n, h=h, scale=scale, minor=scale-1, last=h-1, trim=trim)
    whole = n*(n+1)*(n+2)*h*(h+1)//6
    lost = 6+trim*(2*h-trim+1)
    return "Two cuts only one column wide", source, params, whole-lost


def cases():
    return (
        _tips(401_000_000_000_007, 307_000_000_000_013, 67_000_000_000_004, 129_000_000_000_003),
        _notches(10**15, 240_000_000_000_001),
        _skew(10**12+39, 333_333_333_337),
        _quota(103, 117, 107, 15),
        _pitch(9_000_000_000_001, 8_000_000_000_005, 1_200_000_000_001),
        _slivers(10**15-43, 10**15, 17_000_000_000_087, 10**15),
    )
