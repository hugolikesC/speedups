"""Print supplies and route signs for a small climbing wall competition."""

import json


def _compact(value):
    return json.dumps(value, separators=(",", ":")).encode("ascii")


def _job(job, left=b"", right=b""):
    command, expression, data = map(_compact, job)
    return b"[" + command + b"," + left + expression + b"," + right + data + b"]"


def cases():
    invoice = (
        "sum", "sum(qty*price for qty, price in packs)",
        {"packs": [[4, 125], [2, 210]], "wall": 'Slab [A], "The Arch"'},
    )
    # Print a scorecard for each pair of routes.
    cards = (
        "ranges", "sum(copies for i in range(n) for j in range(i))",
        {"n": 5, "copies": 3},
    )
    circuit = (
        "walk", "",
        {
            "next": [1, 2, 0],
            "signs": [
                ["Start here, left lane", "A -> B"],
                ["B -> C", 'Turn at "C"'],
                ["C -> A", "Finish [A]"],
            ],
        },
    )
    # Five walls need 8, 11, 14, 17 and 20 labels. Sheets of eight cost 175 cents.
    labels = ("rounded", "", [5, 3, 15, 8, [0, 0, 175, 0, 0, 0, 0, 0, 0, 0]])
    pairs = _job(cards, left=b" ")
    sheets = _job(labels, left=b" ", right=b" ")
    return (
        ("Wall print invoice", _job(invoice)),
        ("Route pair cards", pairs),
        ("Circuit signs", _job(circuit, right=b" ")),
        ("Label sheets", sheets),
        ("Spaced invoice", json.dumps(invoice, separators=(" ,  ", " : ")).encode("ascii")),
        ("Escaped command", pairs.replace(b'"ranges"', br'"r\u0061nges"', 1)),
        ("Extra circuit field", _compact(circuit + ("east",))),
        ("Missing outer bracket", sheets[:-1]),
    )
