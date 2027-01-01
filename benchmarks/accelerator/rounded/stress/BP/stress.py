"""Signed totals on schedules with only three or four distinct rates."""


def cases():
    # The three runs of x-2y are 2..9, 8..15 and 14..20.
    # Sum their cubes using squared triangular numbers.
    cubes = (23, 2, -15, 17, (0, 0, 0, 0, 0, 0, 1, -6, 12, -8))
    subtotal = 45**2 - 1 + 120**2 - 28**2 + 210**2 - 91**2

    # (x+1)(y+2)(y-1) vanishes at the two outer rates 1 and -2.
    # The middle rates give -2(x+1) over x=1..8.
    ends = (14, -3, 13, 13, (-2, -2, 1, 0, 1, 1, 0, 0, 1, 0))

    n = 10**15
    m = (n - 1) // 3

    # With n=3m+1 the rates -1, 0, 1 last m+1, m, m slots.
    # The middle x sum is m(3m+1)/2, exactly one third of the total.
    # Thus 333333*x*(3*y²-2) cancels and y³ contributes just -1.
    balance = (n, 3, -n, n, (0, -666666, 0, 0, 0, 0, 0, 0, 999999, 1))

    # For z=y+2, charge x²*z + x*z² + 3*z³. Slot zero contributes 24.
    # Then z=1,0,-1 for m slots each, with ties at m, 2m and 3m.
    # Pair i with 2m+i for i=1..m. Each pair costs (2-4m)(i+m).
    staircase = (n, -3, 0, 3*m, (24, 4, 36, 2, 4, 18, 0, 1, 1, 3))
    paired = (1 - 2*m) * m * (3*m + 1)

    return (("cubes", cubes, subtotal), ("ends", ends, -88),
            ("balance", balance, -1), ("staircase", staircase, 24 + paired))
