"""Billing differences from one- and two-unit changes to large capacities."""


def _day_rate():
    total = 0
    for day in range(5):
        for slot in range(251 + day):
            total += (7 + slot - day) * (day + 1)
    return total


def _freight():
    total = 0
    for depot in range(3):
        for zone in range(2):
            for batch in range(depot + zone + 1):
                for item in range(97 + 2*depot + zone + batch):
                    total += (batch + 1) * (item - depot)**2 - 7*zone
    return total


def cases():
    n = 10**15
    base = n - 1
    start = n - 6
    limit = n - 7
    # Two independent unit extensions take the second difference of
    # the cubic charge prefix, leaving the difference of adjacent cubes.
    cross = 0
    for k in range(3):
        for r in range(k + 1):
            t = limit + k + 2*r
            cross += 3*t*t + 3*t + 1
    return (
        (
            "seat-delta",
            "sum((2*i-1)*unit for i in range(2) for j in range(seats+1*i))",
            {"unit": 83, "seats": n},
            83,
        ),
        (
            "storage",
            "sum(2*j+1-2*i for i in range(n) for j in range(base+i))",
            {"n": n, "base": base},
            n*base*base - (n-1)*n*(2*n-1)//6,
        ),
        (
            "shift-cost",
            "sum((2*j-1)*(k-i)*(k-i) for i in range(n) for j in range(2) "
            "for k in range(start+i+2*j))",
            {"n": n, "start": start},
            n * (start**2 + (start + 1)**2),
        ),
        (
            "cross-fee",
            "sum((2*i-1)*(2*j-1)*s*s*s for i in range(2) for j in range(2) "
            "for k in range(3) for r in range(k+1) for s in range(limit+i+j+k+2*r))",
            {"limit": limit},
            cross,
        ),
        (
            "lane-balance",
            "sum((i-j)*(k+1) for i in range(3) for j in range(3) for k in range(4) "
            "for r in range(capacity+i+j) for s in range(buffer+i+k+r))",
            {"capacity": base, "buffer": n},
            60 * (base + 2),
        ),
        (
            "no-postage",
            "sum((j-2*k)*price for i in range(n) for j in range(start+2*i) "
            "for k in range(0))",
            {"n": n, "start": start, "price": 9},
            0,
        ),
        (
            "day-rate",
            "sum((fee+j-i)*(i+1) for i in range(5) for j in range(limit+i))",
            {"fee": 7, "limit": 251},
            _day_rate(),
        ),
        (
            "freight",
            "sum((k+1)*(r-i)*(r-i)-discount*j for i in range(3) for j in range(2) "
            "for k in range(i+j+1) for r in range(base+2*i+j+k))",
            {"base": 97, "discount": 7},
            _freight(),
        ),
    )
