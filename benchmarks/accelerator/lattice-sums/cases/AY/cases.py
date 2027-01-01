"""Controls for partial periods of two floor lines with negative offsets.

Each trace crosses zero. The last incomplete period tests which residues
contribute and which signed level supplies the polynomial weight.
"""


def _tri(n):
    return n * (n + 1) // 2


def _short():
    # The two active remainders of x-8 modulo five are zero and one.
    # The final pair is cut short just after its first member.
    xy = (0, 0, 0, 0, 1, 0, 0, 0, 0, 0)
    minus_one = (-1, 0, 0, 0, 0, 0, 0, 0, 0, 0)
    answer = -(3+4) + 0*(8+9) + (13+14) + 2*18 - (19-7)
    return ("Clipped pair", 19, (1, -8, 5), ">", (1, -10, 5),
            xy, minus_one, answer)


def _wrap(n, d):
    # At x=k*d+t the floors disagree for t<u or t>=d-v. The last
    # partial period crosses both thresholds, reaching the right band.
    q, tail = divmod(n, d)
    u, v = d//4, d//3
    left = (1, -q*d-u, d)
    right = (1, -q*d+v, d)
    extra = (2, 0, 0, 0, 0, 0, 0, 0, 0, -1)
    usual = (1, 0, 0, 0, 0, 0, 0, 0, 0, 0)
    # Each disagreement adds 1-y^3. The low band has y from -q-1
    # through -1. The high band ends at zero, so its partial width
    # affects only the count. Sum the cubes by squaring triangulars.
    hits = q*(u+v) + u + tail-(d-v)
    answer = n + hits + u*_tri(q+1)**2 + v*_tri(q)**2
    return ("Wrap on both sides", n, left, "!=", right, extra, usual, answer)


def _isolated(d, m):
    # Only x=kd+phase rejects <=. There y=k-m. Stop immediately after
    # the last rejection. Opposite signs of y cancel the odd contribution
    # in x*y^2 = (origin+d*y)*y^2, leaving one unpaired positive level.
    phase = d//3
    origin = m*d+phase
    n = (2*m+1)*d+phase+1
    squares = m*(m+1)*(2*m+1)//3
    answer = origin*squares + (n-1)*(m+1)**2
    xyy = (0, 0, 0, 0, 0, 0, 0, 0, 1, 0)
    return ("One last rejection", n, (1, -origin, d), "<=",
            (1, -origin-1, d), (0,)*10, xyy, answer)


def _backwards(d, q, tail):
    # The remainder decreases by one at each step. For x=kd+t, y=x-k-1.
    # Only the final t=d-1 has z=y-1. Thus the cube (x-y)^3 is constant
    # on each accepted run. Full periods pay -x once at x=jd-1.
    cube = (0, 0, 0, 0, 0, 0, 1, -3, 3, -1)
    minus_x = (0, -1, 0, 0, 0, 0, 0, 0, 0, 0)
    answer = (d-1)*_tri(q)**2 - d*_tri(q) + q + tail*(q+1)**3
    return ("Receding remainder", q*d+tail, (d-1, -1, d), "==",
            (d-1, -2, d), cube, minus_x, answer)


def cases():
    return (_short(), _wrap(10**15, 1_000_000_007),
            _isolated(1_000_003, 40_000_000),
            _backwards(101, 10**12+7, 100))
