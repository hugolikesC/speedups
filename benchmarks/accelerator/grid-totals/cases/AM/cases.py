"""Four independent controls for meeting upper and lower grid bounds."""


def _contact(name, size, x0, y0, half):
    # The proposed intersection is (x0, y0+half/2). All vertical
    # coefficients are even, so its right-hand sides are integers.
    m = 250_000_000_000_000
    normals = ((2*m+1, -2*m), (2*m-1, 2-2*m), (-4*m, 4*m-2))
    rules = tuple((u, v, u*x0 + v*y0 + half*(v//2)) for u, v in normals)

    # The three nonnegative slacks sum to zero. Each must vanish.
    # Despite the very close slopes the first two normals have
    # determinant 2, so this is the only real point. Raising it half
    # a row removes the entire integer solution set.
    scale = 200_000
    c = tuple(scale*k for k in (5, 3, -3, -2, 4, -2, 1, -3, 3, -1))
    t = x0-y0
    want = 0 if half else scale*(t**3 - 2*t*t + 3*t + 5)
    return name, size, size, rules, c, want


def _fan(m):
    # All 48 lines pass through (2m,2m). To its left the strongest
    # lower and upper bounds are y >= x and 2y <= x+2m respectively.
    # Those two alone exclude every column to its right. At x=2m
    # there is exactly one legal row, with a nonzero charge of 7.
    tip = 2*m
    lower = tuple((j, -1, (j-1)*tip) for j in range(1, 25))
    upper = tuple((-1, j, (j-1)*tip) for j in range(2, 26))
    rules = tuple(line for pair in zip(upper, lower) for line in pair)
    c = (7, 0, 0, -2, 2, 0, -1, 3, -3, 1)

    # With v=y-x fixed, the integer x runs from 0 to 2m-2v, with
    # mean m-v. The charge v^3 + 2*x*v + 7 therefore contributes
    # (2m+1-2v)*(v^3-2v^2+2m*v+7) for each v=0,...,m.
    # The four power sums s1 through s4 cover this range of v.
    s1 = m*(m+1)//2
    s2 = m*(m+1)*(2*m+1)//6
    s3 = s1*s1
    s4 = s2*(6*s1-1)//5
    want = ((tip+1)*(s3-2*s2+tip*s1+7*(m+1))
            - 2*(s4-2*s3+tip*s2+7*s1))
    return "Forty-eight lines at one vertex", 3*m+1, 3*m+1, rules, c, want


def _thin(x0, y0, q, length):
    # Set h=x-x0 and j=q*(y-y0)-h. The cuts say 0 <= length*j <= h.
    # Only columns on or to the right of the contact can survive, and
    # at h=0 only (x0,y0) survives. Every real slice is under 4/q tall.
    rules = ((1, -q, x0-q*y0),
             (-length-1, length*q, length*q*y0-(length+1)*x0))
    width = x0+4*length
    height = y0+(4*length+2)//q+1
    c = (-11, 0, 0, 0, 0, 0, 8, -12, 6, -1)

    # Since h < 4*length, only j=0,1,2,3 occur. Write t=y-y0.
    # Then h=q*t-j and (length+1)*j <= q*t <= 4*length-1+j.
    # The chosen height includes the largest possible t. Within a
    # class the charge (2*x-y)^3-11 is a cube on an arithmetic progression.
    step = 2*q-1
    want = 0
    for j in range(4):
        lo = ((length+1)*j+q-1)//q
        hi = (4*length-1+j)//q
        n = hi-lo+1
        # Center is twice the mean of 2*x-y. The odd powers of the
        # deviations cancel. Their mean square is step^2*(n^2-1)/12.
        center = 2*(2*x0-y0-2*j) + step*(lo+hi)
        want += n*center*(center**2 + step**2*(n**2-1))//8 - 11*n
    return "Narrow band opening right", width, height, rules, c, want


def cases():
    limit = 10**15
    length = 10**12+3
    return (
        _contact("Contact between two rows", 19, 7, 8, 1),
        _contact("Single point at large coordinates", limit, limit-55, limit-18, 0),
        _fan((limit-1)//3),
        _thin(limit-4*length, limit-5_000_000_100, 997, length),
    )
