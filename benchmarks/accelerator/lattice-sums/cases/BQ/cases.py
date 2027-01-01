"""Squared-floor charges when two rational lines are almost one unit apart."""


def _squares(k):
    """Sum of j² from 1 through k."""
    return k * (k+1) * (2*k+1) // 6


def _parallel(h):
    # Compare the same two-position blocks at gaps 1-1/d and 1+1/d.
    # In both cases y = -j for x = 2j and 2j+1. At the smaller gap
    # z equals -j and -j-1 respectively. Reducing the right numerator
    # by two makes z = -j-1 on both positions, even for j = 0.
    d = 10**15
    step = -(d//2)
    left = (step, d-1, d)
    yes = (0, 0, 0, 0, 0, 7, 0, 0, 1, 0)
    no = (0, 0, 0, 0, 0, -5, 0, 0, 0, 0)

    # (x+7)y² on strict wins and -5y² on ties give (2j+3)j²
    # per pair just below one. Above one both win, giving (4j+15)j².
    s2 = _squares(h-1)
    s3 = (h*(h-1)//2)**2
    return (
        ("Just below one", 2*h, left, ">", (step, 0, d), yes, no, 2*s3 + 3*s2),
        ("Just above one", 2*h, left, ">", (step, -2, d), yes, no, 4*s3 + 15*s2),
    )


def _drift(d):
    # Put r=d-1 and t=x-r. The lines x-t/d and x+1-t/r are
    # separated by 1-t/(d*r), crossing one at t=0. No t<=0 ties.
    # For (j-1)d < t <= jd, y=x-j. Since j<=4<=r, ceil(t/r)
    # is j or j+1. Only t>jr produces z=y. This gives j successive
    # values of y ending at r+jd-j = (j+1)r in each of four blocks.
    r = d-1
    yes = (0, 0, 0, 0, 0, 1, 0, 0, 0, 0)
    no = (0,) * 10
    answer = 0
    for j in (1, 2, 3, 4):
        end = (j+1)*r
        answer += _squares(end) - _squares(end-j)
    return ("Four narrow tie intervals", 5*d, (d-1, r, d), "==",
            (r-1, 2*r, r), yes, no, answer)


def _crossing(h):
    # The lines x+(x-h)/d and x+1-(x-h)/d put the exact unit gap
    # at x=h. Their floors differ by two before it, one there and
    # zero after it. The unequal positions cost 2y² for y=-1,...,h-2
    # and then y=h. The equal positions cost -y² for y=h+1,...,2h.
    d = 10**15 - h
    yes = (0, 0, 0, 0, 0, 2, 0, 0, 0, 0)
    no = (0, 0, 0, 0, 0, -1, 0, 0, 0, 0)
    answer = 2*(1 + _squares(h-2) + h*h) - (_squares(2*h) - _squares(h))
    return ("Two steps down to zero", 2*h+1, (d+1, -h, d), "!=",
            (d-1, d+h, d), yes, no, answer)


def cases():
    return (*_parallel(10**15 // 2), _drift(10**15 // 5), _crossing(37))
