"""Two open price windows with one position between them at both default rates."""


def cases():
    # (-1, g) and (g, n) each contain g positions in the billing period.
    # Their -30 and +30 rates cancel. Only the shared boundary pays 5 * 10.
    n = 10**15 - 1
    g = (n - 1) // 2
    left = ("if", "<", 1, 1 - g, -g, -3, 5)
    right = ("if", ">", -1, g + n, -g * n, 6, 10)
    balanced = ("balanced", n, ("*", left, right), 50)

    # The roots are half-integers. Only g-1 gets the left rate, and only
    # g+1 and g+2 get the right rate. All other positions pay both defaults.
    n = 5 * 10**14
    g = n - 3
    a, b = 2*g - 3, 2*g - 1
    c, d = 2*g + 1, 2*g + 5
    left = ("if", "<", 4, -2*(a+b), a*b, 7, -1000000)
    right = ("if", ">", -4, 2*(c+d), -c*d, -11, 999999)
    amount = 7*999999 + 2*11000000 - (n-3)*999999000000
    sliver = ("sliver", n, ("*", left, right), amount)

    # Each product of distances must exceed one inside its window. Moving
    # the roots slightly inward leaves all interior integers and excludes g.
    n = 10**15
    lo, g, hi = 3*10**14, 5*10**14, 6*10**14
    left = ("if", "<", 1, -lo-g, lo*g + 1, -9, 4)
    right = ("if", ">", -1, g+hi, -g*hi - 1, 13, -7)
    west, east = g-lo-1, hi-g-1
    amount = 63*west + 52*east - 28*(n-west-east)
    inward = ("inward", n, ("*", right, left), amount)
    return balanced, sliver, inward
