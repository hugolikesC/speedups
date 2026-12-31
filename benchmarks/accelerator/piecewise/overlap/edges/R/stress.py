"""Two tariff factors that switch to their first rates on the outer tails."""


def cases():
    m = 10**14
    # Middle intervals [2m, 6m] and (4m, 8m) overlap for 2m ticks.
    # Both tails apply before 2m and from 8m. The shoulders differ by two.
    crossed = ("*", ("if", ">", 1, -8*m, 12*m*m, -3, 7),
               ("if", "<=", -1, 12*m, -32*m*m, 5, 2))
    first = -15*(4*m) - 6*(2*m-1) + 35*(2*m+1) + 14*(2*m)

    k = 10**13
    # (x-k)(x-3k)+1 is negative only on the integer interior of (k, 3k).
    # The other middle covers [3k+1, 9k-1]. Both tails apply on [0, k],
    # at the single intervening tick 3k and from 9k through 10k-1.
    apart = ("*", ("if", ">", 1, -4*k, 3*k*k+1, 4, -2),
             ("if", ">", 1, -12*k, (3*k+1)*(9*k-1), 9, 1))
    second = 36*(2*k+2) + 4*(6*k-1) - 18*(2*k-1)

    n = 10**15 - 1
    h = (n-1)//2
    # The first middle [1, n-2] contains the second middle, just h.
    # The two endpoints pay both outer rates. Count the double root once.
    nested = ("*", ("if", ">", 1, 1-n, n-2, -1000000, 11),
              ("if", "!=", 1, -2*h, h*h, 1000000, -8))
    third = -2*10**12 + 11000000*(n-3) - 88

    return (("crossed", 10*m, crossed, first),
            ("apart", 10*k, apart, second),
            ("nested", n, nested, third))
