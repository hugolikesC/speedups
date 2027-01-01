"""Requests for a small chess tournament with three sections."""

import json


def cases():
    def compact(value):
        return json.dumps(value, separators=(",", ":")).encode("ascii")

    # Rows give the section title, entries and fee in cents.
    fee_job = [
        "sum", "sum(row[1]*row[2] for row in sections)",
        {"sections": [['Open, Hall "A"', 24, 1800],
                      ['Rapid [10+5]', 8, 1200],
                      ['Blitz, "Final" (5+3)', 12, 900]]},
    ]
    fees = compact(fee_job)

    # Rapid is a round robin. Each pair needs two scoresheets.
    sheets = b'["ranges", "sum(2 for i in range(n) for j in range(i))",' + compact({"n": 8}) + b']'

    # The arbiter visits three playing areas in a cycle.
    route = [[1, 2, 0], [35, 20, 40], [[0, 3], [1, 5], [2, 7]]]
    patrol = b'["walk","", ' + compact(route) + b']'

    # The venue charges a premium for the last two of seven rapid rounds.
    hire = b'["curve", "", ' + compact([7, ["if", "<", 0, 1, -5, 3200, 4800]]) + b']'

    spaced = json.dumps(fee_job, separators=(",   ", " : ")).encode("ascii")
    escaped = sheets.replace(b'"ranges"', b'"r\\u0061nges"', 1)
    return (
        ("section fees", fees),
        ("rapid scoresheets", sheets),
        ("arbiter patrol", patrol),
        ("venue hire", hire),
        ("spaced fees", spaced),
        ("escaped ranges", escaped),
        ("extra fee field", fees[:-1] + b',{"discount":100}]'),
        ("missing hire comma", hire.replace(b'"", ', b'"" ', 1)),
    )
