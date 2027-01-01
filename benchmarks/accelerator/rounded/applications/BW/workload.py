"""Total parking margin across possible stays of 30 minutes plus x seconds.

Members get a fixed grace period and one free second per complete block
of k seconds parked. The garage charges for each started minute left
after both allowances. Operating costs accrue for the entire stay.
All money is in hundredths of a cent.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    grace = rng.randint(4, 10)
    k = rng.randint(6, 15)
    entry = 100 * rng.randint(50, 150)
    minute_price = 100 * rng.randint(3, 8)
    second_cost = rng.randint(1, 3)

    # T - floor(T/k) equals ceil((k-1)*T/k). Rounding that result
    # up to a minute gives the same count as rounding up just once.
    a = k - 1
    d = 60 * k
    b = a * 1800 - grace * d + d - 1
    c = (entry - 1800 * second_cost, -second_cost, minute_price,
         0, 0, 0, 0, 0, 0, 0)
    return n, a, b, d, c


def direct(n, a, b, d, c):
    k = d // 60
    grace_seconds = 60 * ((1800 * a + d - 1 - b) // d)
    second_cost = -c[1]
    entry = c[0] + 1800 * second_cost
    minute_price = c[2]
    total = 0
    for x in range(n):
        parked = 1800 + x
        allowance = grace_seconds + parked // k
        billed = (parked - allowance + 59) // 60
        total += entry + minute_price * billed - second_cost * parked
    return total
