"""Four charges with a discount triggered only at the last position."""


def cases():
    # 3x+2 first reaches 20 at x=6, earning the only 25-cent rebate.
    price = (125, 0, -25, 0, 0, 0, 0, 0, 0, 0)
    rebate = ("rebate", (7, 3, 2, 20, price), 7*125 - 25)

    # At x=254 the numerator is exactly zero. At x=255 it is -1.
    # The final (x+1+y)^3 therefore repeats 255^3 in place of 256^3.
    cube = (1, 3, 3, 3, 6, 3, 1, 3, 3, 1)
    charge = (256*257//2)**2 - 256**3 + 255**3
    repeat = ("repeat", (256, -1, 254, 257, cube), charge)

    # x+y = floor((x+1)/n). The terms of -333333*(x+y)^3 cancel
    # everywhere except the final exact multiple of the denominator.
    n = 10**15
    cubic = (1000000, 0, 0, 0, 0, 0, -333333, -999999, -999999, -333333)
    cancel = ("cancel", (n, 1-n, 1, n, cubic), 1000000*n - 333333)

    # y = floor(x/2 + (n-2-x)/(2*k)). The adjustment stays in [0,1/2)
    # until x=2m, when a numerator one below the boundary gives y=m-1.
    # The charge (2+2y-x)*(x+1)^2 vanishes there. Each preceding pair
    # costs 2*(2j+1)^2 + (2j+2)^2. Summing j=0..m-1 gives 2*m^2*n.
    k = 5 * 10**14
    n = k - 1
    m = (n - 1) // 2
    paired = (2, 3, 2, 0, 4, 0, -1, 2, 0, 0)
    pairs = ("pairs", (n, k-1, n-2, 2*k, paired), 2*m*m*n)

    return rebate, repeat, cancel, pairs
