"""Nearly parallel integer edges with large signed cross products.

The identity n*(n-2) - (n-1)**2 = -1 gives a unit determinant even
when the two products have about thirty decimal digits each.
"""


def _squares(h):
    return h*(h+1)*(2*h+1)//6


def _examples(n):
    # Write s = x+y. The two left sides, after reversing the lower bound,
    # are (n-1)*s+x and (n-2)*s+x. For s above z the upper bound fails.
    # For s below z we have x <= z-1, so the lower bound fails as well.
    # On s = z only a <= x <= b survives. The cost x*y*(x+y) becomes
    # z*x*(z-x), summed by the first and second moments of x.
    z = n-1
    a, b = z//5, z-z//5
    rules = ((n, n-1, (n-1)*z+b), (1-n, 2-n, -(n-2)*z-a))
    c = (0, 0, 0, 0, 0, 0, 0, 1, 1, 0)
    first = (a+b)*(b-a+1)//2
    want = z*(z*first - (_squares(b)-_squares(a-1)))
    band = ("Interior of a falling diagonal", n, n, rules, c, want)

    # Both edges are lower limits on y and switch at x = k. For d = y-x
    # they impose x <= k + (n-1)*(d-h) and x <= k + (n-2)*(d-h).
    # At d = h retain k+1 points. Above h every full diagonal contributes
    # -(n-d)*d^2. Below h neither inequality allows a nonnegative x.
    h = n//3
    k = (n-h)//2
    rules = ((n, 1-n, k-(n-1)*h), (n-1, 2-n, k-(n-2)*h))
    c = (0, 0, 0, -1, 2, -1, 0, 0, 0, 0)
    cubes = (n*(n-1)//2)**2 - (h*(h+1)//2)**2
    want = cubes - n*(_squares(n-1)-_squares(h)) - (k+1)*h*h
    triangle = ("Rising triangle with a partial edge", n-h, n, rules, c, want)

    # The signed numerator of the intersection height is exactly -1
    # since (n-1)*u - n*v = -1, despite products close to n cubed.
    # Put r = x-y-(n-3). The limits are x+(n-1)*r <= n-2 and
    # x+(n-2)*r >= n-2. Positive r fails the first and negative r
    # fails the second, so x = n-2 and y = 1. The score is y cubed.
    u, v = n*n-3*n+1, (n-2)**2
    rules = ((n, 1-n, u), (1-n, n-2, -v))
    c = (0, 0, 0, 0, 0, 0, 0, 0, 0, 1)
    point = ("A single point one row above zero", n, n, rules, c, 1)

    # Center the square at (r,r) and call the offsets X,Y. Each wall
    # imposes (d-1)*(s*X+t*Y) + s*X <= d*r. Since |X| <= r and
    # d-1 > 2*r, this is exactly s*X+t*Y <= r on integer points.
    # The diamond has 4*j points at each positive distance j <= r.
    # Transposing its points cancels (x-y)^3 and leaves the unit charge.
    r = n//5
    rules = tuple((s*d, t*(d-1), r*(d+s*d+t*(d-1)))
                  for d in (n, n-1) for s in (-1, 1) for t in (-1, 1))
    c = (1, 0, 0, 0, 0, 0, 1, -3, 3, -1)
    diamond = ("Signed walls around a diamond", 2*r+1, 2*r+1,
               rules, c, 1+2*r*(r+1))
    return band, triangle, point, diamond


def cases():
    return _examples(10**15)
