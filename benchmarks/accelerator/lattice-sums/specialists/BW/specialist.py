"""Price just the print orders that spill into another crate.

For capacity m, growth g and first quantity f, the booked crates have
s = (-f-g*x) mod m spare slots. With p proofs, a spill occurs precisely
when 0 <= s < p. It leaves m-p+s empty slots. Coprimality gives exactly
one order index modulo m for each s, hence at most eight progressions.
The price of a blank on each progression is a quadratic in the order index.
"""


def solve(n, left, rel, right, yes, no, total):
    if not n:
        return 0
    growth, booked, capacity = right
    full = left[1]
    labels = no[0]

    # At indices zero and one all nonconstant powers of x coincide.
    if n <= 2:
        y = full // capacity
        cost = yes[0] + y*yes[2] if y > booked // capacity else labels
        if n == 1:
            return cost
        y = (full + growth) // capacity
        if y > (booked + growth) // capacity:
            return (cost + yes[0] + yes[1] + yes[3] + yes[6]
                    + y*(yes[2]+yes[4]+yes[7]))
        return cost + labels

    proofs = full - booked
    low = capacity - proofs
    cost = n * labels
    # The y, xy and x²y terms are capacity times the blank price.
    base = yes[2] // capacity
    linear = yes[4] // capacity
    square = yes[7] // capacity
    fee = yes[0] - labels + (full + 1 - capacity) * base

    if n <= 4 or n <= proofs:
        # At most eight orders. Avoid finding the inverse on short lists.
        spare = (-booked - 1) % capacity
        for x in range(n):
            if spare < proofs:
                cost += fee + (low + spare) * (base + x*(linear + x*square))
            spare = (spare - growth) % capacity
        return cost

    # Advancing the spare count by one needs g*step congruent to -1
    # modulo m. For 1 < g <= 6, every unit modulo g has fourth power 1.
    # Thus k = m³ mod g makes m*k - 1 divisible by g.
    if growth == 1:
        step = capacity - 1
    else:
        k = capacity**3 % growth
        step = (capacity*k - 1) // growth
    x = (booked + 1) * step % capacity
    if n <= capacity:
        for blanks in range(low, capacity):
            if x < n:
                cost += fee + blanks * (base + x*(linear + x*square))
            x = (x + step) % capacity
        return cost

    if proofs == 1:
        cycles = (n - 1 - x) // capacity + 1
        tail = 0
    else:
        cycles, tail = divmod(n, capacity)

    # Sum the blank price at x+j*m for j from 0 through cycles-1.
    # The first two moments of j*m are shift and shift*(last+end)/3.
    # All progressions therefore share one summed quadratic in x.
    end = cycles * capacity
    if cycles == 1:
        constant, slope, curve = base, linear, square
    else:
        last = end - capacity
        shift = cycles * last // 2
        constant = cycles*base + shift*linear + (shift*(last+end)//3)*square
        slope = cycles * (linear + last*square)
        curve = cycles * square
    cost += cycles * proofs * fee
    if proofs == 1:
        return cost + low * (constant + x*(slope + x*curve))

    if tail:
        # A residue below tail has exactly one more order, at x+end.
        extended = constant + base + end*(linear + end*square)
        longer_slope = slope + linear + 2*end*square
        longer_curve = curve + square
        for blanks in range(low, capacity):
            if x < tail:
                cost += fee + blanks * (extended + x*(longer_slope + x*longer_curve))
            else:
                cost += blanks * (constant + x*(slope + x*curve))
            x = (x + step) % capacity
    else:
        for blanks in range(low, capacity):
            cost += blanks * (constant + x*(slope + x*curve))
            x = (x + step) % capacity
    return cost
