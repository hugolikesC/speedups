"""A mailing desk checks three editions weighing 99, 100 and 101 grams."""

import json


def _compact(value):
    return json.dumps(value, separators=(",", ":")).encode("ascii")


def cases():
    # Each lot records the edition, copy count and paper weight in grams.
    lots = [['Guide, "Spring"', 2, 94], ["Guide [B]", 5, 95], ["Guide, reply slip", 3, 96]]
    batch = ["sum", "sum(row[1]*(row[2]+tare) for row in lots)", {"tare": 5, "lots": lots}]
    sample = "sum(first+insert*x for x in range(n))"
    weights = {"first": 99, "insert": 1, "n": 3}
    # The first 100 grams cost 150 cents. Each extra started band adds 60.
    tiers = [3, ["if", "<=", 0, 1, -1, 150, 210]]
    bands = [3, 1, 198, 100, [90, 0, 60, 0, 0, 0, 0, 0, 0, 0]]
    spaced = json.dumps(batch, separators=(",   ", " : ")).encode("ascii")
    return (
        ("Lot weights", _compact(batch)),
        ("Sample weights", b'["ranges", ' + _compact(sample) + b',' + _compact(weights) + b']'),
        ("Postage threshold", b'["curve","", ' + _compact(tiers) + b']'),
        ("Started weight bands", b'["rounded", "", ' + _compact(bands) + b']'),
        ("Spaced lot record", spaced),
        ("Escaped command", br'["\u0072ounded", "", ' + _compact(bands) + b']'),
        ("Extra band list", _compact(["rounded", "", bands, [100]])),
        ("Missing separator", b'["curve","" ' + _compact(tiers) + b']'),
    )
