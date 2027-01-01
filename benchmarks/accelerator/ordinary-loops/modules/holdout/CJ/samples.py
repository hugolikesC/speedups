"""Function boundaries beside multiline arithmetic and neighboring definitions."""


def cases():
    ledger = b"# Each receipt occupies one ledger row.\n" * 128
    footer = b"# Stock counts include the display units.\n" * 120
    rates = b"""unit_cost = (
    420
    - (15 + 5)
)

"""
    quotes = b"""def quote(n):
    cents = 0
    for i in range(n):
        cents += 7 * i + 50
    return cents

def quote_tax(n):
    return n * 4
"""
    stock = b"""def count(n):
    units = 0
    for i in range(n):
        units += i + 1
    return units
reserve = (
    30
    + 12
)
def counted(n):
    return n - 1

"""
    tiles = b"""panel_area = (
    10 + 2
) * (
    8 + 1
)
def tiles(n):
    area = 0
    for i in range(n):
        area += (
            i * i
            + 3
        )
    return area

def trim(n):
    return 2 * n
"""
    heat = b"""# Heat in whole units
baseline = (
    100
    + 5  # standby
)

def load(n):
    result = 5
    for i in range(n):
        result += i * 2
    return result

# The next line starts a separate calculation.
ceiling = (baseline
           + 200)

def load_limit(n):
    return n + 200"""
    packing = b"""def packs(n):
    total = 0
    for i in range(n):
        total += (i +
                  2)
    return total
shipping = (
    15 + 4
    # Packaging
    + (3 * 6)
)

def unpack(n):
    return n * 3
"""
    return (
        (ledger + rates + quotes, ledger.count(b"\n") + 6, "quote"),
        (stock + footer, 1, "count"),
        (tiles, 6, "tiles"),
        (heat, 7, "load"),
        (packing, 1, "packs"),
        (rates + quotes, 5, "quote"),
        (stock, 1, "counted"),
        (tiles, 3, "tiles"),
        (heat, 7, "load_limit"),
        (packing, 7, "packs"),
    )
