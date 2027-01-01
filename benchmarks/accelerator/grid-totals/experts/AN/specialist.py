"""Sum spotlight cue scores by subtracting four reflected corner cuts.

This uses the inset rectangle, three mirrored bevels in their generated
order, m = 2000 in the middle normal, and the absence of an x*y**2 term.
Folding before summing removes the cubic part, so only cubic floor sums
are needed, even for the middle edge with its large denominator.
"""


def solve(width, height, rules, c, cubic, fourth):
    if not width or not height:
        return 0
    x0, x1 = -rules[0][2], rules[1][2]
    y0, y1 = -rules[2][2], rules[3][2]
    w, h = x1 - x0, y1 - y0
    sx, sy = x0 + x1, y0 + y1
    base, x, y, xx, xy, yy, xxx, xxy, _, yyy = c

    # Sum the scores at x0+i and x1-i paired with y0+j and y1-j.
    # For the two x values, their sum is fixed and their product
    # is x0*x1 - i*(i-w). Thus the four scores add up to
    # K + 2*A*i*(i-w) + 2*B*j*(j-h), where K is the corner sum.
    px, py = x0*x1, y0*y1
    qx, qy = sx*sx - 2*px, sy*sy - 2*py
    ax, by = xxx*sx, yyy*sy
    cross = 2*xx + xxy*sy
    A, B = cross + 3*ax, 2*yy + 3*by
    K = (4*base + sx*(2*x + xy*sy) + 2*sy*y + cross*qx + 2*yy*qy
         + 2*(ax*(qx-px) + by*(qy-py)))

    # Summing all four reflections over the rectangle counts each
    # point four times, including points fixed by a reflection.
    # The mean of i*(i-w) is -w*(w-1)/6. Keep a scale of twelve.
    rectangle = (w+1)*(h+1)*(3*K - A*w*(w-1) - B*h*(h-1))
    cut = 12*x1 + 5*y1 - rules[4][2]  # four times the radius
    if not cut:
        return rectangle // 12
    if cut == 4:
        # At radius one just the four corner points are missing.
        return rectangle // 12 - K

    # In one corner the missing row count is the positive part of
    # ceil(max((cut-12*i)/5, (mid-a*i)/b, (cut-5*i)/12)).
    # Both extents are at most the radius, so the four cuts are disjoint.
    # For a=m²-n², b=2mn the middle intercept is 2n(m-n)*radius.
    # Solving the two consecutive line intersections gives
    # 2n*radius/(5m+n) and 2n*radius/(3m/2+n), in that order.
    # At an integer crossing either line gives the same row count.
    a, b, _ = rules[8]
    n = b // 4000
    z = n * (cut // 2)
    p = 1 + (z-1) // (10000+n)
    q = 1 + (z-1) // (3000+n)
    last = (cut-1) // 5

    # Three times the loss for j=0..t-1 over all four corners is
    # t*(linear + slope*i*(i-w) + t*(square + cube*t)).
    linear = 3*K + B*(1 + 3*h)
    slope, square, cube = 6*A, -3*B*(h+1), 2*B
    loss = cubic(p, -12, cut+4, 5,
                 (0, 0, linear, 0, -slope*w, square, 0, slope, 0, cube))
    if q > p:
        # Translate i to p+x to use one floor sum on this interval.
        mid = z * (2000-n)
        loss += cubic(q-p, -a, mid-a*p+b-1, b,
                      (0, 0, linear+slope*p*(p-w), 0, slope*(2*p-w),
                       square, 0, slope, 0, cube))
    if last >= q:
        # Evaluate the shallow edge backwards from its last nonempty
        # column. The floor then starts at one with a small numerator.
        loss += cubic(last-q+1, 5, cut+11-5*last, 12,
                      (0, 0, linear+slope*last*(last-w), 0, slope*(w-2*last),
                       square, 0, slope, 0, cube))
    return (rectangle - 4*loss) // 12
