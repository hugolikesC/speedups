"""Greenhouse receipts in cents for n separately packed seedling orders.

Order x requests first + step * x seedlings, counting orders from zero.
Each cell in a flat holds one seedling. Customers pay the unit price per
seedling and receive a fixed rebate for each full flat in their own order.
Loose seedlings from different orders cannot share a rebate.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    cells = rng.choice((32, 50, 72, 98, 128))
    params = {
        "n": n,
        "cells": cells,
        "first": rng.randint(cells - 12, cells),
        "step": rng.randint(3, 11),
        "unit": rng.randint(35, 95),
        "rebate": cells * rng.randint(4, 10),
    }
    source = (
        "sum(unit * (first + step * x) - rebate * ((step * x + first) // cells) "
        "for x in range(n))"
    )
    return source, params


def direct(params):
    cells = params["cells"]
    unit = params["unit"]
    flat_price = cells * unit - params["rebate"]
    quantity = params["first"]
    step = params["step"]
    receipts = 0
    for _ in range(params["n"]):
        flats = quantity // cells
        loose = quantity - flats * cells
        receipts += flats * flat_price + loose * unit
        quantity += step
    return receipts
