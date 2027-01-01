"""Check repeated updates to one total, including charges that depend on earlier updates."""


def daily_rent(n, first, step):
    total = 0
    rent = first
    for day in range(n):
        total += rent
        rent += step
    return total


def auditorium_seats(pairs, first, extra):
    # Each pair contains two successive rows of different lengths.
    total = 0
    seats = first
    for pair in range(pairs):
        total += seats
        seats += extra
        total += seats
        seats += extra
    return total


def parking_fees(n, start, spacing, peak):
    total = 0
    minute = start
    for arrival in range(n):
        total += 200
        if minute < peak:
            total += 30
        else:
            total += 60
        minute += spacing
    return total


def parcel_bill(n, first_weight, step, limit, block):
    total = 0
    weight = first_weight
    for parcel in range(n):
        total += 50
        if weight > limit:
            total += 20
            total += 5 * ((weight - limit + block - 1) // block)
        else:
            total += 10
        weight += step
    return total


def loyalty_points(n, first, increase, threshold):
    # The current purchase counts toward the threshold for its own bonus.
    total = 0
    purchase = first
    for visit in range(n):
        total += purchase
        if total >= threshold:
            total += 5
        else:
            total += 1
        purchase += increase
    return total


def settle_orders(n, first, step, credits, fee=2):
    # Redeem a credit once. Orders with a credit also avoid the booking fee.
    total = 0
    price = first
    for order in range(n):
        total += price
        if credits[order]:
            total -= credits[order]
            credits[order] = 0
        else:
            total += fee
        price += step
    return total


def cases():
    yield daily_rent, (0, 20, 2), {}
    yield daily_rent, (61, 10, 3), {}
    yield daily_rent, (245, 500, -2), {}
    yield auditorium_seats, (1, 14, 2), {}
    yield auditorium_seats, (75, 10), {"extra": 1}
    yield auditorium_seats, (32, 80, -1), {}
    yield parcel_bill, (12, 100, 25, 200, 50), {}
    yield parcel_bill, (73, 400, -4, 250, 30), {}
    # The last parcel exactly meets the limit, then one more triggers division.
    yield parcel_bill, (5, 10, 10, 50, 0), {}
    yield parcel_bill, (6, 10, 10, 50, 0), {}
    yield loyalty_points, (1, 10, 1, 10), {}
    yield loyalty_points, (105, 2, 1), {"threshold": 27}
    yield loyalty_points, (20, 8, 0, 500), {}
    yield settle_orders, (4, 20, 2, [3, 0, 5, 0]), {}
    yield settle_orders, (3, 25, -1, [4, 0, 1]), {"fee": 1.5}
    # A bad later credit leaves the first redemption visible.
    yield settle_orders, (4, 16, 3, [2, 0, "pending", 4]), {}
    yield parking_fees, (85, 360, 3, 480), {}
    yield parking_fees, (27, 500, -2, 480), {}
