"""Bill a conference centre for lunch trays delivered over a fixed calendar.

Orders repeat Monday through Sunday. Day zero can fall on any weekday.
A kitchen changes its daily capacity at the start of the change day.
The centre sources overflow elsewhere, so only filled orders earn the
agreed cents per tray. The result is the kitchen's entire bill in cents.
"""


from random import Random


def generate(seed, n):
    rng = Random(seed)
    first_weekday = rng.randrange(7)
    weekday_orders = [rng.randint(65, 140) for _ in range(5)]
    orders = weekday_orders + [rng.randint(30, 95), rng.randint(0, 45)]
    change_day = rng.randrange(1, n) if n > 1 else rng.randint(0, n)
    old_limit = rng.randint(80, 110)
    new_limit = old_limit + rng.choice((-25, -15, 20, 35))
    cents_per_tray = rng.randint(850, 1650)
    return n, first_weekday, orders, change_day, old_limit, new_limit, cents_per_tray


def total(n, first_weekday, orders, change_day, old_limit, new_limit, cents_per_tray):
    delivered = 0
    for day in range(n):
        requested = orders[(first_weekday + day) % 7]
        capacity = old_limit if day < change_day else new_limit
        delivered += min(requested, capacity)
    return delivered * cents_per_tray


def check(n, first_weekday, orders, change_day, old_limit, new_limit, cents_per_tray):
    # Price each weekday separately. Count its occurrences before and
    # after the change, subtracting the cost of trays sourced elsewhere.
    bill = 0
    for weekday, quantity in enumerate(orders):
        offset = (weekday - first_weekday) % 7
        visits = len(range(offset, n, 7))
        before = len(range(offset, change_day, 7))
        missing = before * max(0, quantity - old_limit)
        missing += (visits - before) * max(0, quantity - new_limit)
        bill += (visits * quantity - missing) * cents_per_tray
    return bill
