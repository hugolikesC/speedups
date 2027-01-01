"""Recycled paper inventory, sample cuts, scrap routing and supply costs."""

import json


def cases():
    def compact(value):
        return json.dumps(value, separators=(',', ':')).encode('ascii')

    # Each lot lists reams, sheets per ream and damaged sheets.
    lots = {
        "lots": [[3, 500, 7], [2, 250, 4]],
        "grade": 'Recycled "Book", 80 gsm',
        "note": "Keep [A, B] together. Sort offcuts into bin #3.",
    }
    count = "sum(lot[0]*lot[1]-lot[2] for lot in lots)"
    stock = compact(["sum", count, lots])
    lengths = compact({"base": 20, "stride": 5, "n": 8})
    cuts = b'["ranges", "sum(base+stride*x for x in range(n))", ' + lengths + b']'

    # Scrap passes through sorting, pulping and rolling in a cycle.
    route = compact([[1, 2, 0], [3, 8, 5], [[0, 5], [2, 1]]])
    scrap = b'["walk", "",' + route + b']'
    # Orders start at 350 sheets and rise by 150. Reams cost 480 cents per 500.
    orders = compact([8, 150, 849, 500, [0, 0, 480, 0, 0, 0, 0, 0, 0, 0]])
    price = b'["rounded","", ' + orders + b']'

    spaced = json.dumps(lots, separators=(', ', ' : ')).encode('ascii')
    alternate = b'[  "sum" ,  ' + compact(count) + b' ,   ' + spaced + b' ]'
    escaped = cuts.replace(b'"ranges"', br'"r\u0061nges"', 1)
    return (
        ("Usable recycled sheets", stock),
        ("Sample strip lengths", cuts),
        ("Scrap processing route", scrap),
        ("Whole ream costs", price),
        ("Sheet count with extra spaces", alternate),
        ("Escaped letter in the strip command", escaped),
        ("Extra route field", scrap[:-1] + b',[]]'),
        ("Missing comma before orders", b'["rounded",""' + orders + b']'),
    )
