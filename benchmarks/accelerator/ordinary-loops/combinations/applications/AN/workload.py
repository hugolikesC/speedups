"""Budget the printing cost in cents for n weekly club sign-in lists.

Each meeting needs a fresh dated list with one line per member. A sheet
holds 25 names and the printer charges for each sheet started. An empty
list costs nothing. The club adds a fixed number of members each week.
The seed sets the opening membership, weekly additions and sheet price.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    opening_members = rng.randint(0, 120)
    weekly_additions = rng.randint(0, 6)
    cents_per_sheet = rng.randint(4, 15)
    return n, opening_members, weekly_additions, cents_per_sheet


def total(n, opening_members, weekly_additions, cents_per_sheet):
    members = opening_members
    sheets = 0
    for week in range(n):
        sheets += (members + 24) // 25
        members += weekly_additions
    return sheets * cents_per_sheet


def check(n, opening_members, weekly_additions, cents_per_sheet):
    """Count the meetings that need each successive sheet."""
    if n == 0:
        return 0
    last_size = opening_members + (n - 1) * weekly_additions
    cost = 0
    for capacity in range(0, last_size, 25):
        # Another sheet is needed once membership exceeds this capacity.
        first_week = 0
        if weekly_additions and capacity >= opening_members:
            first_week = (capacity - opening_members) // weekly_additions + 1
        cost += (n - first_week) * cents_per_sheet
    return cost
