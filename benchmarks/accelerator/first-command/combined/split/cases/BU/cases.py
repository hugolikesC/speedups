"""Purchasing and servicing office chairs for a staged office fit-out."""

import json


def cases():
    # Quote lines contain chair counts, unit prices in cents and model labels.
    quote = ["sum", "sum(row[0]*row[1] for row in chairs)", {
        "chairs": [[12, 18900, 'Mesh, 18" seat [blue]'],
                   [8, 14500, 'Task "Plus", L/R arms'],
                   [4, 9200, "Visitor (stackable), set B"]]
    }]
    delivery = ["ranges", "sum(first + growth*x for x in range(n))",
                {"first": 3, "growth": 2, "n": 4}]

    # Chairs move through cleaning, adjustment and inspection stations.
    route = ["walk", "", [[1, 2, 0], [9, 6, 4], [[0, 3], [2, 7]]]]
    # Orders start at three chairs. Buy five casters per chair in packs of 12.
    casters = ["rounded", "", [7, 5, 26, 12, [0, 0, 890, 0, 0, 0, 0, 0, 0, 0]]]

    def compact(job):
        return json.dumps(job, separators=(",", ":")).encode("ascii")

    # Exercise all four combinations of spaces after the two outer commas.
    price = compact(quote)
    weekly = compact(delivery).replace(b'",', b'", ', 2)
    cycle = compact(route).replace(b'",', b'", ', 1)
    packs = compact(casters).replace(b'"",', b'"", ', 1)
    spaced = json.dumps(quote, separators=(" ,  ", " : ")).encode("ascii")
    return (
        ("Chair quote", price),
        ("Weekly deliveries", weekly),
        ("Service rotation", cycle),
        ("Caster packs", packs),
        ("Spaced quote", b"[ \t" + spaced[1:-1] + b"  ]"),
        ("Escaped service command", cycle.replace(b"walk", br"\u0077alk", 1)),
        ("Extra service field", cycle[:-1] + b",[]]"),
        ("Missing caster separator", packs.replace(b'",""', b'" ""', 1)),
    )
