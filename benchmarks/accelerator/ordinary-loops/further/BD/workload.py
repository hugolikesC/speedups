"""Project the change in fleet charges in cents over a mileage schedule.

The trial costs 250 cents to start. Each sample invoice adds a service fee
and covers five more miles than the last. Above the volume threshold the
new plan gives a per-mile credit on the entire invoice. Below or at the
threshold it adds a per-mile surcharge.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    stop = 5 * n + 1
    threshold = 5 + 5 * max(0, n - 1) * rng.randint(32, 64) // 100
    service_fee = rng.randint(8, 25)
    surcharge = rng.randint(1, 6)
    credit = -rng.randint(3, 9)
    return stop, threshold, service_fee, surcharge, credit


def total(stop, threshold, service_fee, surcharge, credit):
    change = 250
    for miles in range(5, stop, 5):
        if miles <= threshold:
            change += service_fee + miles * surcharge
        else:
            change += service_fee + miles * credit
    return change


def check(stop, threshold, service_fee, surcharge, credit):
    invoices = (stop - 1) // 5
    lower = min(invoices, threshold // 5)
    all_miles = 5 * invoices * (invoices + 1) // 2
    lower_miles = 5 * lower * (lower + 1) // 2
    # Give every mile the credit, then adjust the lower tier to its own rate.
    fixed = 250 + invoices * service_fee
    return fixed + all_miles * credit + lower_miles * (surcharge - credit)
