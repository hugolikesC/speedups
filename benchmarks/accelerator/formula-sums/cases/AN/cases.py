"""Six grid sums with exactly one contributing lattice point apiece."""


def cases():
    # Two counters report ticks. The sum and lead are both odd, so
    # x=(total-lead)/2 and y=(total+lead)/2 are integral. Weight the
    # squared skew by the number of ticks, counting the second stream twice.
    total = 999_999_999_999_999
    lead = 123_456_789_012_345
    counters = (
        "counter skew",
        "sum((x + 2*y)*(x - y)**2 for x in range(n) for y in range(h) "
        "if x + y == total and y == x + lead)",
        dict(n=10**15, h=777_777_777_777_777, total=total, lead=lead),
        ((3*total + lead) // 2) * lead**2,
    )

    # Two nearly parallel calibration limits give a signed score in points.
    # The third constraint caps their sum at the sum of their minima.
    # Both must bind. Subtracting them gives x-y=1, then y=level-a.
    a = 400_000_000_000_011
    level = 499_999_999_999_999
    row = level - a
    calibration = (
        "close slopes",
        "sum((x - y)**3 - 2*x*y for x in range(n) for y in range(h) "
        "if a*x - (a - 1)*y >= level and (a + 1)*x - a*y >= level + 1 "
        "and (2*a + 1)*x <= (2*a - 1)*y + 2*level + 1)",
        dict(n=10**15, h=10**15, a=a, level=level),
        1 - 2*row*(row + 1),
    )

    # Two sensor bands in millivolts. The first forces 3x+2y=26, hence
    # (x,y)=(4+2k,7-3k). The other reading is -27+19k, in [-29,-25)
    # only at k=0. The product of the two score factors is in mV squared.
    bands = (
        "narrow bands",
        "sum((x + 3*y)*(2*x - y - 2) for x in range(n) for y in range(h) "
        "if low < 3*x + 2*y and 3*x + 2*y < low + 2 "
        "and edge <= 2*x - 5*y and 2*x - 5*y < edge + 4)",
        dict(n=19, h=17, low=25, edge=-29),
        25 * (-1),
    )

    # Panel side lengths start at one millimetre. Only the largest panel
    # clears the weighted length cutoff. Area times semiperimeter is in mm³.
    width = 140_000_000_000_000
    height = 100_000_000_000_000
    panel = (
        "last panel",
        "sum((x + 1)*(y + 1)*(x + y + 2) for x in range(n) for y in range(h) "
        "if 5*(x + 1) + 3*(y + 1) > goal)",
        dict(n=width, h=height, goal=5*width + 3*height - 1),
        width * height * (width + height),
    )

    # One scan line, time measured in half ticks. For y=0 the interval
    # [mark-1,mark+1) contains just one even value, mark-1. Score the
    # selected sample by its squared one-based index plus a fixed offset.
    mark = 10**15 - 1
    sample = (
        "half tick",
        "sum((x + 1)**2 + 9 for x in range(n) for y in range(h) "
        "if 2*x + 1 >= mark + 3*y and 2*x < mark + 1 - y)",
        dict(n=10**15, h=1, mark=mark),
        ((mark + 1) // 2)**2 + 9,
    )

    # A parcel contains 14 g and 22 g pieces. All exact fillings have
    # counts (17+11k,13-7k). Strict pack limits exclude both neighbours.
    # Each 22 g piece takes two touches. Score pieces times touches.
    parcel = (
        "exact parcel",
        "sum((x + y)*(x + 2*y) for x in range(n) for y in range(h) "
        "if 14*x + 22*y == mass and 6 < x and 28 > x)",
        dict(n=37, h=31, mass=524),
        30 * 43,
    )
    return counters, calibration, bands, panel, sample, parcel
