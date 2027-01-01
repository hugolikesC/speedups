"""Total waiting time by summing consecutive break lengths in closed form.

For the generated schedules let g = y-x. A break costs L*g + P*g²,
where P is the number of pairs and L is the initial group size minus P.
At a given x the admissible breaks form the inclusive interval

    max(shortest, early-2*x) .. min(longest, late-2*x, height-1-x).

Write Q(t) for the fee summed over breaks from 0 through t. Then
6*Q(t) = t*(t+1)*(2*P*t+K), K = P+3*L, including Q(-1) = 0.
Sum Q at the upper end and subtract Q just before the lower end.
Each end has at most three straight pieces, all with integer slopes.
Their breakpoints need not be merged. Neither callback is needed.
"""


def _ramp(n, z, step_sq, pairs, group, k):
    """Sum 24*Q(t) on n terms, with z the sum of the first and last t.

    Put 2*t = z+h. The terms in h and h³ cancel by symmetry. The
    coefficient of h² is 3*(P*z+group), while the sum of h² is
    step_sq*n*(n²-1)/3, even when the midpoint is a half integer.
    """
    pz = pairs*z
    return n*(z*(z+2)*(pz+k) + (pz+group)*step_sq*(n*n-1))


def solve(width, height, rules, c, cubic, fourth):
    if not width or height <= 1:
        return 0
    shortest, longest = -rules[0][2], rules[1][2]
    early, late = -rules[2][2], rules[3][2]
    linear, pairs = c[2], c[3]
    group = linear + pairs
    k = 3*linear + pairs
    last = height-1

    # The forecast spans at most 2*last. Its generated percentages
    # imply shortest <= early <= last, longest <= late and
    # late+shortest <= ceil(1.74*last) <= 2*last. Hence early-2*x
    # never exceeds last-x and x <= (late-shortest)/2 suffices for
    # shortest <= last-x. Only two tests on x remain.
    start = max(0, (early-longest+1)//2)
    stop = min(width, (late-shortest)//2+1)
    if stop <= start:
        return 0

    # The lower prefix argument is early-1-2*x until shortest-1
    # takes over. Both expressions coincide on an exact crossing.
    cut = min(stop, (early-shortest+1)//2)
    lower = 4*(stop-cut)*shortest*(shortest-1)*(k+2*pairs*(shortest-1))
    if start < cut:
        lower += _ramp(cut-start, 2*(early-start-cut), 4, pairs, group, k)

    # The height limit last-x can win only between its crossings
    # with longest and late-2*x. If so, both crossings are in range
    # because early <= last and late <= last + min(last, width-1).
    left = last-longest
    right = late-last
    if left < right:
        length = right-left
        upper = _ramp(length, 2*longest-length+1, 1, pairs, group, k)
    else:
        left = right = min(stop, (late-longest+1)//2)
        upper = 0
    upper += 4*(left-start)*longest*(longest+1)*(k+2*pairs*longest)
    if right < stop:
        upper += _ramp(stop-right, 2*(late+1-right-stop), 4, pairs, group, k)

    return (upper-lower)//24
