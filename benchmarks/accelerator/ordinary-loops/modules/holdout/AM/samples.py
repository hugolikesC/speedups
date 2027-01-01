"""Arrival and departure totals with names reused in local fare estimates.
The definition line and the enclosing scope distinguish the calculations.
"""


def cases():
    shuttle = (
        b"def arrival(n):\n"
        b"    fare = 0\n"
        b"    for leg in range(n):\n"
        b"        fare += 2 * (leg + 1)\n"
        b"    return fare\n"
        b"\n"
        b"def single_ride(leg):\n"
        b"    def arrival(leg):\n"
        b"        return 2 * (leg + 1)\n"
        b"    return arrival(leg) + 3\n"
    )
    platforms = (
        b"def estimate(n, rates):\n"
        b"    def departure(i):\n"
        b"        return rates[i] + 1\n"
        b"    cost = 0\n"
        b"    for i in range(n):\n"
        b"        cost += departure(i)\n"
        b"    return cost\n"
        b"\n"
        + b"# Departure fees are charged at the platform of origin.\n" * 100
        + b"def departure(n, links, rates, start):\n"
        b"    stop = start\n"
        b"    cost = 0\n"
        b"    for leg in range(n):\n"
        b"        cost += rates[stop]\n"
        b"        stop = links[stop]\n"
        b"    return cost\n"
    )
    landings = (
        b"# Collect the destination fee after each crossing.\n"
        b"def arrival(n, links, rates, start):\n"
        b"    cost = 0\n"
        b"    stop = start\n"
        b"    for leg in range(n):\n"
        b"        stop = links[stop]\n"
        b"        cost += rates[stop]\n"
        b"    return cost\n"
        + b"# The visitor pass includes a fixed landing allowance.\n" * 120
        + b"def visitor_pass(n, rate):\n"
        b"    def arrival(n, rate):\n"
        b"        return n * rate\n"
        b"    return arrival(n, rate) - 4\n"
    )
    transfers = (
        b"unit = 2\n"
        b"def transfer(n):\n"
        b"    def transfer(i):\n"
        b"        departure = unit * i\n"
        b"        arrival = unit * (i + 1)\n"
        b"        return departure + arrival\n"
        b"    total = 0\n"
        b"    for i in range(n):\n"
        b"        total += transfer(i)\n"
        b"    return total\n"
        b"minimum = 1\n"
    )
    passes = (
        b"def departure_fee(n):\r\n"
        b"    def departure(i):\r\n"
        b"        return i + 1\r\n"
        b"    return departure(n) * 2\r\n"
        b"\r\n"
        b"def departure(n):\r\n"
        b"    amount = 0\r\n"
        b"    for leg in range(n):\r\n"
        b"        amount += leg + 1\r\n"
        b"    return amount"
    )
    return (
        (shuttle, 1, "arrival"),
        (shuttle, 8, "arrival"),
        (platforms, 2, "departure"),
        (platforms, 109, "departure"),
        (landings, 2, "arrival"),
        (landings, 130, "arrival"),
        (transfers, 2, "transfer"),
        (transfers, 3, "transfer"),
        (passes, 1, "departure"),
        (passes, 6, "departure"),
    )
