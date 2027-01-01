"""Independent exact fourth-degree reference for rounded lines."""
from math import comb

POWERS = tuple((k-j,j) for k in range(5) for j in range(k+1))


def choose(t, i):
    if t >= 0:
        return comb(t, i)
    return (-1)**i * comb(i-t-1, i)


def value(x, y, coeffs):
    return sum(c*x**i*y**j for c, (i,j) in zip(coeffs, POWERS) if c)


def differences(values):
    while values:
        yield values[0]
        values = [b-a for a, b in zip(values, values[1:])]


def progression(n, a, b, d, c):
    """Group by residue. Use only for inputs whose period is small."""
    from math import gcd
    period = d//gcd(a,d)
    if period > 256:
        raise ValueError("choose a shorter period for this control")
    total = 0
    for r in range(min(n, period)):
        length = (n-1-r)//period+1
        ys = [value(x, (a*x+b)//d, c) for x in range(r, r+period*5, period)]
        total += sum(diff*comb(length, k+1) for k, diff in enumerate(differences(ys)))
    return total


def grid(f):
    """Find binomial coefficients on i+j <= 4, with no rational arithmetic."""
    data = {(i,j): f(i,j) for i,j in POWERS}
    return {(i,j): sum((-1)**(i+j-r-s)*comb(i,r)*comb(j,s)*data[r,s]
                       for r in range(i+1) for s in range(j+1))
            for i,j in POWERS}


def oracle(n, a, b, d, c):
    """Integrate via the top edge and transpose the omitted lower strips.

    The argument of f is always (position, rounded quantity). No reflection
    is required, so the denominator follows ordinary Euclidean remainders.
    """
    def f(x, y):
        return value(x, y, c)
    result, sign = 0, 1
    while n:
        slope, a = divmod(a, d)
        shift, b = divmod(b, d)
        height = (a*(n-1)+b)//d
        table = grid(lambda x, z: f(x, slope*x + shift+z))
        result += sign*sum(w*comb(n, i+1)*comb(height, j) for (i,j), w in table.items() if w)
        if not height:
            break
        # The first height levels are missing before a moving prefix L.
        # A forward difference shifts j to j-1. Summing over x < L then
        # shifts i to i+1. The total degree bound stays at four.
        strips = [(j-1,i+1,w) for (i,j), w in table.items() if j and w]
        if not strips:
            break

        def f(x, y, coeffs=strips):
            return sum(w*choose(x,i)*choose(y,j) for i,j,w in coeffs)

        sign = -sign
        n, a, b, d = height, d, d-b+a-1, a
    return result
