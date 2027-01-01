"""Price two consecutive runs of deliveries using their endpoint charges.

Orders grow by a fixed positive amount and the first fits in the van.
Count backwards from the last order to find how many exceed capacity.
Within either tariff the costs form an arithmetic progression. Pairing
the first and last charges gives twice the average, even for a single
delivery. Keep the doubled totals until the final integer division.
"""


def total(n, first, growth, capacity, van_fee, van_rate, freight_fee, freight_rate):
    if not n:
        return 0
    last = first + (n - 1) * growth
    if last <= capacity:
        return n * (2 * van_fee + van_rate * (first + last)) // 2

    # An order at exactly the limit stays in the van.
    freight = 1 + (last - capacity - 1) // growth
    vans = n - freight
    first_freight = first + vans * growth
    last_van = first_freight - growth
    van_pair = 2 * van_fee + van_rate * (first + last_van)
    freight_pair = 2 * freight_fee + freight_rate * (first_freight + last)
    return (vans * van_pair + freight * freight_pair) // 2
