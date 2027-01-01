"""Controls for signed floor comparisons near integer boundaries."""


def _cubes(n):
    return (n * (n + 1) // 2) ** 2


def _thirds():
    # Both lines track x/3. At x=0 the first misses zero by 1/d. At
    # x=18 the second misses six by 1/d. The interior perturbations
    # are nonnegative and smaller than a third, so all 17 interiors tie.
    d = 10**15 - 1
    yes = (0, 0, 0, 1, -2, 1, 0, 0, 0, 0)  # (x-y)^2
    no = (2,) + (0,) * 9
    answer = (0 - (-1))**2 + 17*2 + (18 - 6)**2
    return ("Just below zero and six", 19, (d//3+1, -1, d),
            "!=", (d//3-1, 17, d), yes, no, answer)


def _opposite(n):
    # Relative to -x, the two fractions are (x-1)/(n-2) and x/n.
    # Their order reverses. The first drops below zero only at x=0
    # and reaches one at x=n-1, where the second falls short by 1/n.
    # Interior ties cost -y^3 = x^3. The exceptions cost (2x+y)^3.
    yes = (0,) * 9 + (-1,)
    no = (0,) * 6 + (8, 12, 6, 1)
    answer = -1 + _cubes(n-2) + n**3
    return ("Opposite endpoint discrepancies", n, (3-n, -1, n-2),
            "==", (1-n, 0, n), yes, no, answer)


def _repeat(d):
    # d is a power of two >= 4. The odd rate visits residue zero only
    # at x=0 and x=d on this closed cycle. Subtracting 1/d changes the
    # floor exactly there. The two values of 3+x+2y reduce to 3 and 1.
    a = -(d//2+1)
    yes = (27, 27, 54, 9, 36, 36, 1, 6, 12, 8)
    return ("Both ends of a descending cycle", d+1, (a, 0, d),
            ">", (a, -1, d), yes, (0,)*10, 3**3 + 1**3)


def _alternating(h):
    # The second line differs from -x/2 by (h-x)/d. Its magnitude is
    # below 1/2, so odd x always tie. At even x=2k>h the second floor
    # is one below -k, beginning just 1/d past the crossing for odd h.
    # Every point costs one, with k^3 extra at those even positions.
    d = 10**15
    n = 2*h + 1
    yes = (1,) + (0,)*9
    no = (1,) + (0,)*8 + (-1,)
    return ("Alternation just below a negative integer", n, (-1, 0, 2),
            "<=", (-d//2-1, h, d), yes, no, n + _cubes(h) - _cubes(h//2))


def cases():
    return (_thirds(), _opposite(10**15), _repeat(2**49), _alternating(2**39+1))
