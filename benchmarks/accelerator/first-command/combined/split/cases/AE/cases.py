"""Plan garden path edging, fan-shaped paving and walking routes."""

import json


def cases():
    def compact(value):
        return json.dumps(value, separators=(",", ":")).encode("ascii")

    # Five paths grow from six metres to ten, with edging on both sides.
    counts = {"first": 6, "n": 5}
    edging = b'["sum","sum(2*(first+x) for x in range(n))",' + compact(counts) + b']'
    fan = b'["ranges", "sum(base+i+j for i in range(rows) for j in range(i+1))",' + compact(
        {"base": 3, "rows": 4}
    ) + b']'
    route = b'["walk","", ' + compact([
        ["Gate, east", 'Bench "Rose"', 6],
        ['Bench "Rose"', "Pond [north]", 7],
        ["Pond [north]", "Herbs, beds 1-3", 8],
    ]) + b']'
    # Each path needs its own order of eight-piece edging packs.
    packs = b'["rounded", "", ' + compact([5, 2, 19, 8, [0, 0, 1, 0, 0, 0, 0, 0, 0, 0]]) + b']'

    return (
        ("Edging metres", edging),
        ("Paving in a fan", fan),
        ("Quoted garden landmarks", route),
        ("Edging packs per path", packs),
        ("Spaced edging fields",
         b'[  "sum" ,   "sum(2*(first+x) for x in range(n))" ,  { "first" : 6,  "n" : 5 } ]'),
        ("Escaped route command", route.replace(b'"walk"', br'"w\u0061lk"', 1)),
        ("Unexpected extra paving field", fan[:-1] + b',["gravel"]]'),
        ("Missing comma before pack data", packs.replace(b'"", [', b'"" [', 1)),
    )
