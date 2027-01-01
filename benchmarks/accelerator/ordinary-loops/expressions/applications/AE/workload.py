"""Sum a warehouse's signed shipping quotes over successive turns.

Before deducting a standing order in pieces, the warehouse quotes how many
full cartons it could ship. A negative stock balance means a backlog, so
the quote is minus the number of cartons needed to cover the shortfall.
Only the standing order changes stock. The result sums the quotes in cartons.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    pieces_per_carton = rng.choice((6, 12, 18, 24, 36))
    opening_stock = rng.randint(-pieces_per_carton, 30 * pieces_per_carton)
    order_size = rng.randint(1, 2 * pieces_per_carton)
    return n, opening_stock, order_size, pieces_per_carton


def total(turns, opening_stock, order_size, pieces_per_carton):
    quoted = 0
    stock = opening_stock
    for turn in range(turns):
        quoted += stock // pieces_per_carton
        stock -= order_size
    return quoted


def check(turns, opening_stock, order_size, pieces_per_carton):
    quoted = 0
    for turn in range(turns):
        balance = opening_stock - turn * order_size
        if balance < 0:
            quoted -= (-balance + pieces_per_carton - 1) // pieces_per_carton
        else:
            quoted += balance // pieces_per_carton
    return quoted
