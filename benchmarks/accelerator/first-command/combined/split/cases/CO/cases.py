"""Plant pot orders and display supplies at a small nursery."""

import json


def cases():
    def compact(item):
        return json.dumps(item, separators=(",", ":")).encode("ascii")

    # Each order lists pot count, soil per pot in ml and a shelf label.
    order = {"lots": [[6, 350, '4" pot, mint'], [8, 600, "Basil [green]"],
                      [3, 900, "Rosemary {deep}, rack B"]]}
    soil = "sum(lot[0]*lot[1] for lot in lots)"
    # Row i holds i+1 pots. The back rows take larger pots.
    tiers = "sum(base+rise*i for i in range(n) for j in range(i+1))"
    rack = {"base": 350, "rise": 125, "n": 5}

    # The first 20 pots cost 85 cents each. Later pots cost 70 cents.
    prices = [35, ["if", "<", 0, 1, -20, 85, 70]]
    # Five new pots per day, eight per tray, 45 cents per occupied tray-day.
    trays = [7, 5, 12, 8, [0, 0, 45, 0, 0, 0, 0, 0, 0, 0]]
    display = compact(["ranges", tiers, rack])
    loose = json.dumps(["sum", soil, order], separators=(",   ", " : "))
    return (
        ("Soil order", b'["sum", ' + compact(soil) + b',' + compact(order) + b']'),
        ("Stepped display", display),
        ("Bulk pricing", b'["curve","", ' + compact(prices) + b']'),
        ("Tray rental", b'["rounded", "", ' + compact(trays) + b']'),
        ("Spaced order", loose.replace("[", "[  ", 1).encode("ascii")),
        ("Escaped range name", display.replace(b"rise", b"r\\u0069se", 1)),
        ("Unknown tray command", compact(["round", "", trays])),
        ("Quoted price array", compact(["curve", "", compact(prices).decode("ascii")])),
    )
