"""Catalogue mass in positive dimensions W=x+1 and H=y+1.

Every allowed ratio interval contains 2. At height H the upper width is
the least of the high-ratio edge, the blank width, and the rail limit
minus H. The first increases and the other two never increase. The last
eligible height is where the low ratio still fits both integer caps.
Widths strictly below that ratio can be subtracted in one pass over the
same height range, regardless of which upper limit binds.

The mass is s*W*H + r*(W+H) + k. The formulas below keep six times the
mass so all power sums use integers. The generated ratio families take
a bounded number of operations without scanning rows or residue classes.
"""


def _ratio6(n, t, p, d, strict, s, r, k):
    """Six times the mass up to width floor((p*H-strict)/d), 1 <= H <= n."""
    if d == 1:
        if strict:
            # W < H is half the square after removing the diagonal.
            return t*(s*(3*t-2*n-1)+6*r*(n-1)) + 6*k*(t-n)
        # W <= 2*H. Sum the cubic row mass with no steps to remove.
        return 2*t*(s*(6*t+2*n+1)+r*(8*n+7)+6*k)
    a, rem = divmod(p, d)
    m = (rem*n-strict)//d
    # Start every height with the final residual level m. For width
    # bound w=a*H+m, twice the row mass is
    # w*((s*H+r)*(w+1)+2*(r*H+k)). Sum using t=n*(n+1)/2,
    # sum H² = t*(2*n+1)/3 and sum H³ = t².
    u = 2*m+1
    v = 2*n+1
    sheet = 3*a*a*t + a*u*v + 3*m*(m+1)
    rail = a*(a+2)*v + 3*(a*u+2*m)
    total = t*(s*sheet + r*rail + 6*k*a) + 3*m*n*(r*(m+1)+2*k)
    if not m:
        return total

    # Remove width a*H+i at heights H=1..L where jump i is absent.
    # Six times that correction, as a polynomial in i and L, is
    # L*((L+1)*(s*a*(2*L+1)+3*(s*i+r*(a+1))) + 6*(r*i+k)).
    # With remainder one, L=d*i for a strict lower edge (a=1)
    # and L=d*i-1 for an inclusive upper edge (a=2).
    if rem == 1:
        z = m*(m+1)//2
        if strict:
            loss = d*z*(s*(d*(2*d+3)*z+1) + (d+1)*u*(s+2*r) + 6*(r+k))
        else:
            loss = (z*(s*d*(d*(4*d+3)*z+2-(2*d+1)*u)
                       + r*(3*d+2)*(d*u-3) + 6*d*k) - 6*k*m)
        return total-loss

    # The only remaining edge is 12/5. Pair (i,L) = (2j-1,5j-3)
    # with (2j,5j-1). In the polynomial above their sheet coefficients
    # add to 1300j³-1155j²+491j-78, the rail coefficients to
    # 570j²-348j+72 and the clip coefficients to 60j-24.
    pairs = m//2
    z = pairs*(pairs+1)//2
    loss = (z*(s*(1300*z-770*pairs+106) + r*(380*pairs-158) + 60*k)
            + pairs*(72*r-78*s-24*k))
    if m & 1:
        # One odd jump remains, with L = 5*pairs+2.
        loss += (5*pairs+2)*(13*s*m*(5*pairs+3) + r*(57*pairs+33) + 6*k)
    return total-loss


def solve(width, height, rules, c, cubic, fourth):
    if not width or not height:
        return 0
    (minus_b, a, _), (d, minus_p, _), (_, _, stock) = rules
    b, p = -minus_b, -minus_p
    limit = (stock+4)//2
    last = min(height, width*b//a, limit*b//(a+b))
    if not last:
        return 0
    if last == 1:
        # Only widths 1 and 2 can occur at unit height.
        return (c[0] if a == b else 0) + (c[0]+c[1] if width >= 2 and limit >= 3 else 0)

    s = c[4]
    r = c[1]-s
    k = c[0]-s-2*r
    # First the ratio binds, then possibly the blank, then the rails.
    stop = min(last, width*d//p, limit*d//(p+d))
    end_sum = last*(last+1)//2
    start_sum = stop*(stop+1)//2
    total = _ratio6(stop, start_sum, p, d, 0, s, r, k)
    total -= _ratio6(last, end_sum, a, b, 1, s, r, k)
    flat = min(last, limit-width)
    if flat > stop:
        # A rectangle of widths 1..width and heights stop+1..flat.
        count = flat-stop
        hsum = (stop+flat+1)*count//2
        total += 3*width*((width+1)*(s*hsum+r*count)+2*(r*hsum+k*count))
        start_sum += hsum
        stop = flat
    if stop < last:
        # Substitute w=limit-H in the row mass. The resulting cubic
        # uses the same endpoint power sums as the two ratio edges.
        t = limit*(limit+1)
        total += 3*(end_sum-start_sum)*(s*(end_sum+start_sum+t)-r-2*k)
        total -= (s*(2*limit+1)+r)*(end_sum*(2*last+1)-start_sum*(2*stop+1))
        total += 3*(last-stop)*(r*t+2*k*limit)
    return total//6
