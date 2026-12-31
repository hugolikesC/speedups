"""Supplier credits posted while building a run of identical cabinets."""

from random import Random


SOURCE = (
    "sum(((doors * panel_cents if test_a*x*x + test_b*x + test_c != 0 else 0) "
    "if lot_a*x*x + lot_b*x + lot_c <= 0 else 0) "
    "+ doors * hinges * hinge_cents * "
    "(x + 1 if qty_a*x*x + qty_b*x + qty_c == 0 "
    "else (1 if qty_a*x*x + qty_b*x + qty_c > 0 else 0)) "
    "for x in range(n))"
)


def generate(seed, n):
    """Create a supplier agreement for n cabinets, with prices in cents."""
    rng = Random(seed)
    last = max(0, n - 1)
    first_lot = last * rng.randint(8, 25) // 100
    last_lot = last * rng.randint(65, 94) // 100
    middle = (first_lot + last_lot) // 2

    # One complimentary inspection set per half of the qualifying lot.
    # A one-cabinet lot can supply just one set.
    early = rng.randint(first_lot, middle)
    late = rng.randint(min(middle + 1, last_lot), last_lot)

    # The hardware supplier's quoted minimum may exceed the actual run.
    minimum = max(12, (n * rng.randint(45, 107) + 99) // 100)
    return {
        "n": n,
        "doors": rng.randint(1, 2),
        "panel_cents": rng.randint(50, 560),
        "hinges": rng.randint(2, 4),
        "hinge_cents": rng.randint(3, 24),
        "lot_a": 1,
        "lot_b": -(first_lot + last_lot),
        "lot_c": first_lot * last_lot,
        "test_a": 1,
        "test_b": -(early + late),
        "test_c": early * late,
        "qty_a": 0,
        "qty_b": 1,
        "qty_c": 1 - minimum,
    }


def direct(params):
    n = params["n"]
    doors = params["doors"]
    panel_cents = params["panel_cents"]
    hinges = params["hinges"]
    hinge_cents = params["hinge_cents"]
    lot_a = params["lot_a"]
    lot_b = params["lot_b"]
    lot_c = params["lot_c"]
    test_a = params["test_a"]
    test_b = params["test_b"]
    test_c = params["test_c"]
    qty_a = params["qty_a"]
    qty_b = params["qty_b"]
    qty_c = params["qty_c"]
    return sum(
        ((doors * panel_cents if test_a*x*x + test_b*x + test_c != 0 else 0)
         if lot_a*x*x + lot_b*x + lot_c <= 0 else 0)
        + doors * hinges * hinge_cents *
        (x + 1 if qty_a*x*x + qty_b*x + qty_c == 0
         else (1 if qty_a*x*x + qty_b*x + qty_c > 0 else 0))
        for x in range(n)
    )
