"""Four controls for repeated, rescaled and nearly coincident grid bounds."""


def _triangle(a, b, n):
    # For integer t, k*t <= k*h+k-1 still means t <= h. Include
    # negative right sides, identical copies and a weaker parallel cap.
    # The bottom diagonal follows from the two coordinate minima.
    cap = a+b+n-1
    rules = []
    for k in (10**15, 10**15-1, 3, 17, 1, 2, 10**12+9, 10**15):
        edge = (k, k, k*cap+k-1)
        rules.extend((edge, (-k, 0, -k*a+k-1), (k, k, k*(cap+1)),
                      (0, -k, -k*b+k-1), edge, (-k, -k, -k*(a+b))))

    # x=a+i, y=b+j with i,j nonnegative and i+j<n. Level t=i+j
    # has t+1 points. Sum (t+1)*(t+s)^3 with s=a+b.
    s = a+b
    first = n*(n-1)//2
    second = first*(2*n-1)//3
    third = first*first
    fourth = second*(6*first-1)//5
    want = (fourth + (3*s+1)*third + 3*s*(s+1)*second
            + s*s*(s+3)*first + n*s**3)
    c = (0, 0, 0, 0, 0, 0, 1, 3, 3, 1)
    return "Repeated triangle edges", a+n+1, b+n+2, tuple(rules), c, want


def _line(n):
    # The tightest bounds leave 5x-7y within 1/k of one. Their real
    # strip has positive width, but one is the only integer it contains.
    rules = []
    for k in (3, 11, 29, 10**6, 2**41, 10**14, 10**15//7):
        tight = (5*k, -7*k, k+1)
        rules.extend(((5*k, -7*k, 2*k), (-5*k, 7*k, 0), tight,
                      (-5*k, 7*k, 1-k), tight))

    # The nonnegative solutions are (3+7j, 2+5j). Both far edges
    # include exactly j=0 through n-1. The expanded (5x-7y)^3 has
    # very large signed terms but contributes just one per point.
    c = (0, 0, 0, 0, 0, 0, 125, -525, 735, -343)
    return "A thin strip around one line", 7*n-3, 5*n-2, tuple(rules), c, n


def _empty(side):
    # Before the final change every integer point has x+y=side-1.
    # All the upper bounds permit a fractional increase smaller than
    # one. Tightening the last repeated bound by a single unit forces
    # a strictly positive increase, removing the whole integer diagonal.
    t = side-1
    rules = []
    for k in (2, 3, 5, 13, 2**32, 10**14, 10**15-1, 10**15):
        upper = (k, k, k*t+k-1)
        lower = (-k, -k, -k*t)
        rules.extend((upper, lower, lower, upper, (k, k, k*side), lower))
    u, v, w = rules[-1]
    rules[-1] = (u, v, w-1)
    c = (1, 0, 0, 0, 1, 0, 0, 0, 0, 0)
    return "One unit erases a diagonal", side, side, tuple(rules), c, 0


def _diamond(r):
    # |x-a|+|y-b| <= r has four faces. For any normal (u,v) its
    # maximum above the center is r*max(|u|,|v|). The additional
    # slanted lines and coordinate bounds touch only the corners.
    a, b = r+3, 2*r+1
    rules = []
    k = 5*10**14
    for i, j in ((1, 1), (1, 2), (2, 1)):
        for u, v in ((i, j), (-i, j), (i, -j), (-i, -j)):
            cap = u*a+v*b+r*max(i, j)
            rules.extend(((u, v, cap), (k*u, k*v, k*cap),
                          (k*u, k*v, k*cap+k-1)))
    rules.extend(((1, 0, a+r), (-1, 0, r-a), (0, 1, b+r), (0, -1, r-b),
                  (0, 0, 0), (0, 0, 10**30)))
    rules.extend(rules[:5])

    # A displacement i along one axis allows 2*(r-|i|)+1 choices
    # along the other. Sum i² times that multiplicity for the moment
    # on either axis. Reflection kills all terms odd in either offset.
    count = 1+2*r*(r+1)
    moment = r*(r+1)*(r*r+r+1)//3
    want = 250000*((a*a*b-4*a*b*b)*count + (b-4*a)*moment)
    c = (0, 0, 0, 0, 0, 0, 0, 250000, -1000000, 0)
    return "Redundant corner contacts", 2*r+8, 3*r+5, tuple(rules), c, want


def cases():
    return (_triangle(10**14+9, 2*10**14+7, 3*10**14-53),
            _line(10**14+3), _empty(10**15), _diamond(19))
