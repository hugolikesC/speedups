"""One-pass reductions for the fixed BW screen-printing margin expression."""


def solve(tables, expr):
    """Sum the BW margin in thousandths of a cent. The schema is fixed."""
    orders, suppliers, inks, crews = tables
    if not all(tables):
        return 0

    units = printed = screens = passes = sales = 0
    for finished, proofs, colours, price in orders:
        copies = finished + proofs
        units += finished
        printed += copies
        screens += colours
        passes += colours * copies
        sales += finished * price

    blanks = bands = freight = 0
    for price, rebate, band, delivery in suppliers:
        blanks += price - rebate
        bands += band
        freight += delivery

    # This subtotal covers every order and supplier pair, still in cents.
    base = (
        len(suppliers) * sales - bands * units
        - blanks * printed - len(orders) * freight
    )
    if screens == passes == 0:
        return 1000 * base * len(inks) * len(crews)

    mixing = residue = ink_per_pass = 0
    for per_kg, grams, lost, fee in inks:
        mixing += fee
        residue += per_kg * lost
        ink_per_pass += per_kg * grams
    ink = screens * (1000 * mixing + residue) + passes * ink_per_pass

    preparation = pay_per_pass = 0
    for setup, wash, minutes, rate in crews:
        preparation += (setup + wash) * rate
        pay_per_pass += minutes * rate
    labour = screens * preparation + passes * pay_per_pass

    # Each pair subtotal repeats once for every choice of the omitted tables.
    cents = base * len(crews) - labour * len(suppliers)
    return 1000 * cents * len(inks) - ink * len(suppliers) * len(crews)
