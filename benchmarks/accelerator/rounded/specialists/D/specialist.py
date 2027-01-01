"""Total material charge across reel widths, in integer microcents."""


def solve(n, a, b, d, c):
    # The quote is (width+x)*y*(linear+gain*y), with positive linear
    # and 13 <= a <= 71. Every crossing adds a charge per unit width.
    if not n:
        return 0
    linear, gain = c[4], c[8]
    k = 2*(c[2] // linear) - 1
    first = b // d
    last = (a*(n-1) + b) // d

    # Twice the width sum before x is x*(x+k). Start by charging every
    # width for the final turn count, then refund each unearned turn.
    total = n*(n+k)*last*(linear + gain*last)
    h = last - first
    if not h:
        return total // 2

    # Turn first+i+1 starts at x_i = (phase+d*i)//a and costs
    # initial+step*i per unit width. Rounding upward includes exact ties.
    phase = (first+1)*d - b + a - 1
    initial = linear + (2*first+1)*gain
    step = 2*gain
    if h == 1:
        x = phase // a
        return (total - initial*x*(x+k)) // 2
    if h <= a:
        for numerator in range(phase, phase+d*h, d):
            x = numerator // a
            total -= initial*x*(x+k)
            initial += step
        return total // 2

    # Group i by residue modulo a. Each next crossing in a group moves
    # right by d and adds step*a to the price. At most a residues in all.
    cycles, extra = divmod(h, a)
    for lo, hi, m in ((0, extra, cycles+1), (extra, a, cycles)):
        count = hi - lo
        if not count:
            continue

        # Center the m prices at their mean for each residue. This leaves
        # just two sums involving x_i. The mean price rises by step per i.
        shift = k + d*(m-1)
        price = initial + step*lo + gain*a*(m-1)
        prices = count*(price + gain*(count-1))
        positions = weighted = 0
        for numerator in range(phase+d*lo, phase+d*hi, d):
            x = numerator // a
            positions += x
            weighted += price*x*(x+shift)
            price += step

        # Expand (x+d*t)*(x+k+d*t) for 0 <= t < m. The constant
        # correction uses sum(t) and sum(t^2). The price deviation adds
        # step*a*d*(2*x+shift) times the centered sum of squares m*(m^2-1)/12.
        correction = (3*k + d*(2*m-1))*prices
        correction += gain*a*(m+1)*(2*positions + count*shift)
        total -= m*weighted + d*m*(m-1)*correction // 6
    return total // 2
