"""Map measurements, visitor walks and edging orders for wildflower beds."""

import json


def _compact(value):
    return json.dumps(value, separators=(",", ":")).encode("ascii")


def cases():
    area = "sum(bed[0]*bed[1] for bed in beds)"
    beds = {"beds": [[3, 5, 'West "Meadow", [A]'], [4, 6, "Bellflowers, east"],
                     [2, 11, "Gate {south}"]]}
    plan = _compact(("sum", area, beds))

    # Six borders start at four metres and grow by two metres per bed.
    lengths = "sum(start+step*x for x in range(n))"
    sizes = {"start": 4, "step": 2, "n": 6}
    borders = _compact(("ranges", lengths, sizes)).replace(b'","', b'", "', 1)

    # The gate leads to a circuit of three beds with distances in metres.
    path = [[1, 2, 3, 1], [8, 12, 15, 10], [[0, 0], [0, 5], [2, 1]]]
    walk = b'["walk","", ' + _compact(path) + b']'

    # Each border uses its own whole ten-metre rolls of edging.
    rolls = [6, 2, 13, 10, [0, 0, 1, 0, 0, 0, 0, 0, 0, 0]]
    order = b'["rounded", "", ' + _compact(rolls) + b']'

    spaced = json.dumps(("sum", area, beds), separators=(", ", " : "))
    alternate = b'[  ' + spaced[1:-1].encode("ascii") + b'  ]'
    escaped = order.replace(b'"rounded"', b'"r\\u006funded"', 1)
    extra = walk[:-1] + b',["gate"]]'
    quoted = _compact(("ranges", lengths, _compact(sizes).decode("ascii")))

    return (
        ("Bed areas", plan),
        ("Border lengths", borders),
        ("Visitor circuit", walk),
        ("Edging rolls", order),
        ("Spaced bed map", alternate),
        ("Escaped order command", escaped),
        ("Extra route field", extra),
        ("Quoted border data", quoted),
    )
