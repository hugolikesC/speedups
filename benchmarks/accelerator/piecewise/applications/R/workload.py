"""Net maintenance reserve for an expanding print run."""


def generate(seed, n):
    """Choose a service contract and return its length and daily cash flow."""
    catalogue = seed * 1_000_000_007 + 2_718_281_828

    def pick(first, count):
        nonlocal catalogue
        catalogue, option = divmod(catalogue, count)
        return first + option

    start = pick(20, 31)
    forecast = n * (2 * start + n - 1) // 2
    covered = forecast * pick(20, 11) // 100
    heavy = forecast * pick(62, 13) // 100
    warranty_rate = pick(2, 4)
    standard_rate = pick(7, 5)
    heavy_rate = pick(13, 8)
    cleaning = -100 * pick(50, 101)

    # Twice the opening meter on day x is x*x + (2*start - 1)*x.
    slope = 2 * start - 1
    later = ("if", ">=", 1, slope, -2 * heavy, heavy_rate, standard_rate)
    rate = ("if", "<", 1, slope, -2 * covered, warranty_rate, later)
    deposit = ("*", ("+", start, "x"), rate)
    invoice = ("if", "==", 0, 1, 1 - n, cleaning, 0)
    return n, ("+", deposit, invoice)


def direct(n, expr):
    """Accumulate bundles on the meter and apply the final cleaning invoice."""
    _, deposit, invoice = expr
    _, volume, rate = deposit
    start = volume[1]
    _, _, _, _, covered_offset, warranty, later = rate
    _, _, _, _, heavy_offset, heavy, standard = later
    covered_until = -covered_offset // 2
    heavy_from = -heavy_offset // 2
    invoice_day, cleaning = -invoice[4], invoice[5]

    meter = total = 0
    for bundles in range(start, start + n):
        if meter < covered_until:
            price = warranty
        elif meter >= heavy_from:
            price = heavy
        else:
            price = standard
        total += bundles * price
        meter += bundles
    if 0 <= invoice_day < n:
        total += cleaning
    return total
