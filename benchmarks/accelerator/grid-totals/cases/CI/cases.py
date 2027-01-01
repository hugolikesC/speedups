"""Columns with subunit vertical extent can hold either zero or one point."""


def _thirds(m):
    # 0 <= 3*y-2*x <= 1. Every three columns hit the lower edge,
    # hit the upper edge, and miss. There is one extra lower hit at 3*m.
    # The weight (x+y)^3 gives (5k)^3 and (5k+2)^3 in block k.
    rules = ((2, -3, 0), (-2, 3, 1))
    c = (0, 0, 0, 0, 0, 0, 1, 3, 3, 1)
    t = m*(m-1)//2
    squares = t*(2*m-1)//3
    want = 250*t*t + 150*squares + 60*t + 8*m + (5*m)**3
    return ("Two hits then a miss", 3*m+1, 2*m+1, rules, c, want)


def _empty(d):
    # The lower and upper slopes differ by just 4/(d*(d+1)).
    # Put R=d*y-(d-4)*x. The two bounds imply
    # 1 <= R <= (2*d+4*x)/(d+1) < 4 for 0 <= x <= d/2.
    # Every real interval has positive length, but d is divisible by
    # four so an integer point would require R divisible by four.
    rules = ((d-4, -d, -1), (3-d, d+1, 2))
    c = (1, 1, 1, 0, 1, 0, 0, 0, 0, 0)
    side = d//2+1
    return ("Nearly parallel bounds with no hits", side, side, rules, c, 0)


def _last(d, height):
    # At column x the gap is x/d. The strip requires
    # 1 <= d*(x+y-height+2) <= x+1. Only the last column reaches d,
    # and equality there admits exactly y=height-d.
    b = d*(height-2) + 1
    rules = ((-d, -d, -b), (d-1, d, b))
    # (1+x+2*y)^3 at (d-1,height-d)
    c = (1, 3, 6, 3, 12, 12, 1, 6, 12, 8)
    return ("Only the last column touches", d, height, rules, c, (2*height-d)**3)


def _taper(k):
    # 9k*|3y-x| <= min(x,24k-x). The widest cross section is 8/9.
    # Points (3i,i) occur for i=0..8k and weigh 12*i^3 each.
    # Only the central interval 9k <= x <= 15k permits |3y-x|=1.
    # Its extra pairs (3i+1,i), (3i+2,i+1), for 3k <= i < 5k,
    # have combined weight 6*((i+1)^4-i^4), which telescopes.
    a, b, end = 9*k, 27*k, 24*k
    rules = ((-a-1, b, 0), (a-1, -b, 0),
             (1-a, b, end), (1+a, -b, end))
    c = (0, 0, 0, 0, 0, 0, 0, 1, 1, 0)  # x*y*(x+y)
    t = 8*k*(8*k+1)//2
    want = 12*t*t + 6*((5*k)**4 - (3*k)**4)
    return ("Tapered strip with a solid middle", end+1, 8*k+1, rules, c, want)


def cases():
    return (_thirds(13),
            _empty(10**15 - 4),
            _last(600_000_000_000_007, 10**15),
            _taper(35_000_000_000_001))
