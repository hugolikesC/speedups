"""Count ordered emblem placements for the four fixed festival frames.

Use positive banner dimensions W=x+1 and H=y+1. The ratio wedge is
W/5 <= H <= W. Every projection is between 7_431_448 W and 14_122_754 W
there, so the largest is less than twice the smallest. The maximum stop
is at least twice the minimum. Thus every banner failing a minimum stop
passes all maximum stops. Subtract that union of failures just once.

Both regions have a decreasing upper outline cut by H <= W and the
canvas height. At H=W/5 the 15 degree projection alone bounds W by
9_400_000 / (9_659_258 + 2_588_190/5) times the template span. Thus
the width cap is redundant and W/5 is always below the height cap.
"""


def _straight(last, diagonal, flat, a, b):
    """Six times the sum for the straight caps, minus the whole lower wedge."""
    # At fixed W, summing W*H*(a*(W-1)+b*(H-1)) over 1 <= H <= t
    # and multiplying by six gives W*t*(t+1)*(3*a*(W-1)+2*b*(t-1)).
    # For t=W this reduces to (3*a+2*b)*(W**4-W**2).
    d = diagonal
    s = d * (d + 1)
    total = (3*a + 2*b) * s * (s - 2) * (2*d + 1) // 10
    if flat > d:
        # Subtract two rectangles to include d < W <= flat, H <= d.
        total += s * (flat*(flat+1) * (a*(flat-1) + b*(d-1))
                      - s * (a+b) * (d-1))

    # Remove W > 5H for all columns 1..last. In the rectangle ending
    # at (last, m), restore W <= 5H. For H=j the restored row costs
    # 5*j**2*(5*j+1)*((10*a+3*b)*j - (2*a+3*b)) in scaled units.
    m = last // 5
    if m:
        g = m * (m+1)
        squares = g * (2*m+1) // 6
        total -= g * last * (last+1) * (a*(last-1) + b*(m-1))
        total += squares * ((50*a + 15*b)*(3*g-1) - 5*(2*a+3*b)) - 15*b*g*g
    return total


def _edge(left, right, u, v, stop, A, B, fourth):
    """One shifted prefix for left < W <= right, with A=3a and B=2b."""
    start = left + 1
    intercept = stop - u*start
    if start == right:
        t = intercept // v
        return start*t*(t+1) * (A*(start-1) + B*(t-1))
    # Substitute W=start+i into A*W*(W-1)*(t+t²) + B*W*(t³-t).
    # Shifting avoids a second floor sum for the discarded prefix.
    p = A*start*(start-1)
    q = A*(2*start-1)
    weights = (0, 0, p-B*start, 0, q-B, p, 0, A, q, B*start, 0, 0, A, B, 0)
    return fourth(right-left, -u, intercept, v, weights)


def solve(width, height, rules, c, cubic, fourth):
    """Specialized to the tilt order, common stops and costs in generate."""
    if width <= 2 or not height:
        return 0  # W < width, and the sole 1 by 1 banner has no partner
    u0, v0, bound = rules[2]
    u1, v1, _ = rules[3]
    u2, v2, _ = rules[4]
    u3, v3, _ = rules[5]
    top = bound + u0 + v0
    fail = u0 + v0 - rules[6][2] - 1  # strict rejection on an integer grid
    a, b = c[1], c[2]
    A, B = 3*a, 2*b

    # For r=H/W, adjacent projections u_i+v_i*r cross in increasing
    # order at r near .354, .543 and .767, all inside [1/5,1]. As W
    # grows the active upper cuts therefore occur in order 3,2,1,0.
    # A pair crosses at W=stop*(v_j-v_i)/(u_i*v_j-u_j*v_i). Give a
    # tie to the earlier edge. Rounding down preserves the envelope.
    last = 5*top // (5*u0 + v0)
    diagonal = top // (u3 + v3)
    if diagonal > height:
        diagonal = height
        left = min((top-v0*height)//u0, (top-v1*height)//u1,
                   (top-v2*height)//u2, (top-v3*height)//u3)
    else:
        left = diagonal
    total = _straight(last, diagonal, left, a, b)
    end = top*(v3-v2) // (u2*v3-u3*v2)
    if left < end:
        total += _edge(left, end, u3, v3, top, A, B, fourth)
        left = end
    end = top*(v2-v1) // (u1*v2-u2*v1)
    if left < end:
        total += _edge(left, end, u2, v2, top, A, B, fourth)
        left = end
    end = top*(v1-v0) // (u0*v1-u1*v0)
    if left < end:
        total += _edge(left, end, u1, v1, top, A, B, fourth)
        left = end
    if left < last:
        total += _edge(left, last, u0, v0, top, A, B, fourth)

    # The union of the two strict failures uses the larger height
    # limit, first frame 0 then frame 3. Its intersection with H=W/5
    # gives the final column to subtract. Both outlines may include
    # columns with no integer heights, where the two prefixes cancel.
    last = 5*fail // (5*u3 + v3)
    diagonal = fail // (u0 + v0)
    if diagonal > height:
        diagonal = height
        left = max((fail-v0*height)//u0, (fail-v3*height)//u3)
    else:
        left = diagonal
    total -= _straight(last, diagonal, left, a, b)
    end = fail*(v3-v0) // (u0*v3-u3*v0)
    if left < end:
        total -= _edge(left, end, u0, v0, fail, A, B, fourth)
        left = end
    if left < last:
        total -= _edge(left, last, u3, v3, fail, A, B, fourth)
    return total // 6
