"""Total a print broker's commission on successive issues of a booklet.

Each issue adds four pages and one bundle of copies. The budget grows by
a fixed amount per issue. The broker earns a lower percentage on invoices
above budget. Prices are cents and commissions accumulate in hundredths
of a cent so that no individual invoice needs rounding.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    copies = 50 * rng.randint(3, 12)
    bundle = 10 * rng.randint(1, 4)
    pages = 4 * rng.randint(3, 8)
    per_page = rng.randint(1, 4)
    setup = 100 * rng.randint(350, 850)
    full = rng.randint(6, 10)
    reduced = rng.randint(2, 4)

    # Set the budget line through quotes for two issues, then allow a
    # one-cent adjustment to test which invoices qualify at the crossings.
    early = rng.randint(1, 3)
    late = rng.randint(5, 9)
    first_quote = setup + per_page * (copies + early * bundle) * (pages + 4 * early)
    last_quote = setup + per_page * (copies + late * bundle) * (pages + 4 * late)
    increase = (last_quote - first_quote) // (late - early)
    budget = first_quote - early * increase + rng.choice((-1, 0, 0, 1))
    return n, copies, bundle, pages, per_page, setup, budget, increase, full, reduced


def total(n, copies, bundle, pages, per_page, setup, budget, increase, full, reduced):
    commission = 0
    for i in range(n):
        quantity = copies + bundle * i
        invoice = setup + per_page * quantity * (pages + 4 * i)
        allowance = budget + increase * i
        rate = full if invoice <= allowance else reduced
        commission += rate * invoice
    return commission


def check(n, copies, bundle, pages, per_page, setup, budget, increase, full, reduced):
    # Four extra pages for every existing copy, plus the new copies at
    # their new page count. Both contributions grow by four pages per bundle.
    invoice = setup + copies * pages * per_page
    change = (4 * copies + (pages + 4) * bundle) * per_page
    billed = eligible = 0
    for _ in range(n):
        billed += invoice
        if invoice <= budget:
            eligible += invoice
        invoice += change
        change += 8 * bundle * per_page
        budget += increase
    return reduced * billed + (full - reduced) * eligible
