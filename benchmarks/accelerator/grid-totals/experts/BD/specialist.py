"""Keyboard preview scores from a central square and four identical caps.

The application places an integer centre at 44..56 percent of each axis
and takes at most 39 percent of the shorter travel as the radius. Even
after rounding, the whole guide square fits the grid. Independent changes
of sign and exchange of the two offsets preserve all the guide tests.
"""


def solve(width, height, rules, c, cubic, fourth):
    if not width or not height:
        return 0

    # In move order the centre is (x,y). Either order gives the same
    # region in offset coordinates because the bevels exchange axes.
    right = rules[0][2]
    radius = (right + rules[1][2]) // 2
    x, y = right - radius, rules[2][2] - radius
    if c[8]:
        x, y = y, x
    # Start with six keys moving along one straight axis. Turning after
    # x frames removes the 2*x*j cross term on each remaining frame j.
    steps = x + y
    base = steps*(steps+1)*(2*steps+1) - 6*x*y*(y+1)
    if radius == 0:
        return base

    # Average the cubic over reflections. Only the centre value and
    # squared offsets survive, with coefficients 3+6*x+6*y and 3+6*y.
    # Exchanging axes lets both take their mean 3*w. Thus an offset
    # (s,j) contributes base + 3*w*(s*s+j*j) to the symmetric total.
    w = 1 + steps + y
    d, a, boundary = rules[4]
    reach = (boundary + rules[5][2]) // 2

    # The larger absolute offset receives coefficient d, the other a.
    # The last admissible diagonal point is (k,k), so the whole central
    # square fits and two offsets beyond k cannot coexist. Each axis
    # has mean square k*(k+1)/3 inside that square.
    k = reach // (d+a)
    side = 2*k + 1
    square = side*side*(base + 2*w*k*(k+1))

    # In the right cap, k < s <= radius and -t <= j <= t, where
    # t = floor((reach-d*s)/a) lies in [0,k]. Summing the score over j
    # gives (2*t+1)*(base + w*(3*s*s + t*(t+1))).
    start = k + 1
    n = radius - k
    b = reach - d*start
    if n <= 6:
        cap = 0
        for s in range(start, radius+1):
            t = b // a
            cap += (2*t+1)*(base + w*(3*s*s + t*(t+1)))
            b -= d
    else:
        # Substitute s = start+i. One cubic floor sum suffices because
        # the odd terms disappeared before summing the columns.
        constant = base + 3*w*start*start
        linear = 6*w*start
        weights = (constant, linear, 2*constant+w, 3*w, 2*linear,
                   3*w, 0, 6*w, 0, 2*w)
        cap = cubic(n, -d, b, a, weights)
    return square + 4*cap
