"""Theatre lighting checks for a four-cue dress rehearsal."""

import json


def cases():
    def compact(value):
        return json.dumps(value, separators=(",", ":")).encode("ascii")

    # Each lighting bank lists fixture count, watts per fixture and position.
    banks = {"banks": [[4, 150, "Apron, left"], [2, 90, 'Bar "B" [rear]']],
             "cue": '1. Preset, "Moonrise"'}
    load = b'["sum","sum(bank[0]*bank[1] for bank in banks)", ' + compact(banks) + b']'

    # Fade times in seconds increase by one on each successive cue.
    times = {"base": 2, "delta": 1, "n": 4}
    fades = b'["ranges", "sum(base+delta*x for x in range(n))",' + compact(times) + b']'

    # Return to cue 2 after the first pass. The wash brightens halfway through.
    routing = [[1, 2, 3, 1], [2, 3, 4, 5], [[0, 4], [1, 6]]]
    cycle = b'["walk","",' + compact(routing) + b']'
    levels = compact([4, ["if", "<", 0, 1, -2, 35, 70]])
    wash = b'["curve", "", ' + levels + b']'

    spaced = b'[  "sum" ,  "sum(bank[0]*bank[1] for bank in banks)" ,  '
    spaced += json.dumps(banks, separators=(", ", " : ")).encode("ascii") + b'  ]'
    escaped = cycle.replace(b'"walk"', b'"\\u0077alk"', 1)
    extra = fades[:-1] + b',"encore"]'
    missing = b'["curve",""' + levels + b']'

    return (("Lamp load", load), ("Fade times", fades),
            ("Cue cycle", cycle), ("Wash levels", wash),
            ("Spaced load", spaced), ("Escaped command", escaped),
            ("Extra cue field", extra), ("Missing comma", missing))
