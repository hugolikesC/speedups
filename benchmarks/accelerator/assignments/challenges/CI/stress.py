"""Legal affine blocks at and immediately inside the coefficient limits."""


def cases():
    extremes = (
        "extremes",
        "net, fee = 1000000 * fee - 1000000, -1000000 * net + 1000000",
        ("net", "fee"),
        ((0, 1000000, -1000000), (-1000000, 0, 1000000)),
    )

    neighbors = (
        "neighbors",
        "total += 999999 * yard\n"
        "total += yard\n"
        "total -= 1000000 * spare\n"
        "total -= -999999\n"
        "total += 1\n"
        "yard *= -1000000\n"
        "spare *= 999999\n"
        "spare += 1",
        ("yard", "spare", "total"),
        ((-1000000, 0, 0, 0), (0, 999999, 0, 1), (1000000, -1000000, 1, 1000000)),
    )

    cancellation = (
        "cancellation",
        "reserve = (1000000*1000000*1000000*1000000 + 1000000)*units"
        " - units*(1000000*1000000*1000000*1000000) - 1000000\n"
        "rebate = reserve*1000000 - (1000000*999999)*units + 999999*1000000\n"
        "difference = reserve - rebate",
        ("units", "reserve", "rebate", "difference"),
        ((1, 0, 0, 0, 0), (1000000, 0, 0, 0, -1000000),
         (1000000, 0, 0, 0, -1000000), (0, 0, 0, 0, 0)),
    )

    swap = (
        "swap",
        "left2, right2, inset_A = right2, left2, -1000000\n"
        "right2 += inset_A\n"
        "left2 -= inset_A\n"
        "margin = 1000000 * (left2 + right2)\n"
        "inset_A, margin = margin, inset_A",
        ("margin", "right2", "inset_A", "left2"),
        ((0, 0, 0, 0, -1000000), (0, 0, 0, 1, -1000000),
         (0, 1000000, 0, 1000000, 0), (0, 1, 0, 0, 1000000)),
    )

    factors = (
        "factors",
        "charge *= 1 - 1000000 - 1\n"
        "count *= (3 - 1) * (500001 - 1)\n"
        "rebate *= 1000000 - 1000*1000\n"
        "rebate -= charge - count + 1000000",
        ("charge", "count", "rebate"),
        ((-1000000, 0, 0, 0), (0, 1000000, 0, 0), (1000000, 1000000, 0, -1000000)),
    )

    columns = (
        "columns",
        "Q1,Q2,Q3,Q4,Q5,Q6,Q7,Q8,Q9,Q10 = Q10,1000000*Q1,-1000000*Q2,"
        "999999*Q3,-999999*Q4,Q5+1000000,Q6-1000000,-1000000,1000000,Q9-Q8",
        ("Q1", "Q2", "Q3", "Q4", "Q5", "Q6", "Q7", "Q8", "Q9", "Q10"),
        ((0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0),
         (1000000, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
         (0, -1000000, 0, 0, 0, 0, 0, 0, 0, 0, 0),
         (0, 0, 999999, 0, 0, 0, 0, 0, 0, 0, 0),
         (0, 0, 0, -999999, 0, 0, 0, 0, 0, 0, 0),
         (0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1000000),
         (0, 0, 0, 0, 0, 1, 0, 0, 0, 0, -1000000),
         (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, -1000000),
         (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1000000),
         (0, 0, 0, 0, 0, 0, 0, -1, 1, 0, 0)),
    )

    cascade = (
        "cascade",
        "roll = 1000 * pitch\n"
        "used = roll * 1000\n"
        "roll -= 1000 * pitch\n"
        "loss = used + 999999\n"
        "loss += 1\n"
        "used, loss = loss, used\n"
        "roll = used - loss\n"
        "pitch *= -1\n"
        "used += 1000000 * pitch\n"
        "loss += 999999 * pitch\n"
        "pitch, roll = roll, pitch\n"
        "loss -= roll",
        ("roll", "pitch", "used", "loss", "store"),
        ((0, -1, 0, 0, 0, 0), (0, 0, 0, 0, 0, 1000000),
         (0, 0, 0, 0, 0, 1000000), (0, 2, 0, 0, 0, 0), (0, 0, 0, 0, 1, 0)),
    )

    positive = (1000000, -1000000, 1000000, -1000000, 1000000, -1000000, 1000000)
    negative = (-1000000, 1000000, -1000000, 1000000, -1000000, 1000000, -1000000)
    dense = (
        "dense",
        "north = north - south + east - west + credit - debit + 1\n"
        "north *= 1000000\n"
        "debit, credit, west, east, south = north, -1*north, north, -1*north, north",
        ("north", "south", "east", "west", "credit", "debit"),
        (positive, positive, negative, positive, negative, positive),
    )
    return extremes, neighbors, cancellation, swap, factors, columns, cascade, dense
