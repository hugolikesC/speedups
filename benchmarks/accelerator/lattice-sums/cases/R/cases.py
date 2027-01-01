"""Four schedules where only the last pair of floors agrees.

Each row gives the label, length, left line, comparison, right line,
two cubic coefficient tuples and the independently computed sum.
"""


def _rising(n):
    # Put t = n-1. The lines are x + (t-x)/n and x - (t-x)/t.
    # The first floor is x. The other is x-1 until they meet at t.
    # The cost changes from -x*y² to (1+x+y)³ at that point.
    t = n - 1
    yes = (1, 3, 3, 3, 6, 3, 1, 3, 3, 1)
    no = (0, 0, 0, 0, 0, 0, 0, 0, -1, 0)
    answer = (1 + 2*t)**3 - (t*(t-1)//2)**2
    return ("Meet at the last integer", n, (t, t, n), "==", (n, -t, t),
            yes, no, answer)


def _falling(n):
    # The lines are -x-1+x/n and -x+(t-1-x)/t. The first floor
    # is -x-1. The second is -x up to the last turn, then -x-1.
    # At t their unrounded values differ by just 1/(n*t).
    # Each unequal pair costs w*(x+y)³ = -w. The tie costs w*t+1.
    t = n - 1
    w = 333333
    yes = (0, 0, 0, 0, 0, 0, w, 3*w, 3*w, w)
    no = (1, w, 0, 0, 0, 0, 0, 0, 0, 0)
    answer = -w*t + (w*t + 1)
    return ("Last tie below zero", n, (-t, -n, n), "!=", (-n, t-1, t),
            yes, no, answer)


def _parallel(h):
    # The second numerator is the first minus n-1. Only a remainder
    # of n-1 can yield equal floors. At x=2j the first floor is j
    # with remainder h+j. At x=2j-1 it is j with remainder j-1.
    # Thus only x=2h ties, even though the lines never cross.
    n = 2*h + 1
    yes = (0, 0, 0, 0, 0, 0, 0, -1, 0, 0)
    no = (0, 0, 0, 0, 0, 0, 0, 0, 1, 0)
    # Each pair (2j-1,2j) contributes (4j-1)*j² under x*y².
    # Change the last term from 2h³ to -4h³ under -x²*y.
    cubes = (h*(h+1)//2)**2
    squares = h*(h+1)*(2*h+1)//6
    answer = 4*cubes - squares - 6*h**3
    return ("Parallel lines tie once", n, (h+1, h, n), "<=",
            (h+1, -h, n), yes, no, answer)


def _small(h):
    # Before x=t the left floor is negative and the right nonnegative.
    # Each -j for j=1..h occurs three times on the left, contributing
    # 3*(j³-2j). At x=t both floors are zero and the charge is nine.
    t = 3*h
    yes = (9, 0, 0, 0, 0, 0, 0, 0, 0, 0)
    no = (0, 0, 2, 0, 0, 0, 0, 0, 0, -1)
    linear = h*(h+1)//2
    answer = 3*(linear**2 - 2*linear) + 9
    return ("Meeting at zero", t+1, (1, -t, 3), ">=", (-1, t, 4),
            yes, no, answer)


def cases():
    limit = 10**15
    return (_rising(limit), _falling(limit-7), _parallel(limit//2-1), _small(17))
