"""Estimate a rented press's installation and running costs in cents.

The shop pays $58,500 on installation, even if it runs no shifts. The
hourly rate includes supervision for any shift that starts before training
ends. A wear allowance adds a few cents per hour for each hour already
logged at shift start. Shift length, training hours and rates vary by quote.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    hours = rng.choice((6, 8, 10, 12))
    training = rng.randint(8, 47)
    regular = 100 * rng.randint(48, 86)
    supervised = regular + 100 * rng.randint(35, 65)
    wear = rng.randint(1, 4)
    return n, hours, training, regular, supervised, wear


def total(n, hours, training, regular, supervised, wear):
    cost = 5850000
    for i in range(n):
        logged = i * hours
        rate = supervised if logged < training else regular
        allowance = wear * logged
        cost += hours * (rate + allowance)
    return cost


def check(n, hours, training, regular, supervised, wear):
    # A partial training shift incurs the premium for its entire length.
    assisted = min(n, (training + hours - 1) // hours)
    rental = n * hours * regular
    premium = assisted * hours * (supervised - regular)
    # Each earlier shift raises each later shift's cost by wear * hours**2.
    pairs = n * (n - 1) // 2
    return 5850000 + rental + premium + pairs * wear * hours**2
