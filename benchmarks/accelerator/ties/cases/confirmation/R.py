import json
import random


TITLE = "Knitting patterns by yarn size and required metres"
DESCRIPTION = (
    "Shuffled pairs of hat patterns sort by a code combining yarn size and "
    "product line, then by the total metres listed for the brim and body."
)

_STYLES = ("Ribbed beanie", "Cabled beanie")
_BODY_METRES = (200, 170, 145, 120, 95, 70)


def make(n, seed):
    rng = random.Random(seed)
    rows = []
    for i in range(n):
        line, size = divmod(i // 2, len(_BODY_METRES))
        code = f"{size + 1}-{line + 1:04d}"
        base = _BODY_METRES[size]
        # The materials sheet quotes each component in five-metre increments.
        materials = json.dumps({
            "brim_m": 5 * (base // 20 + rng.randint(-1, 1)),
            "body_m": base + 5 * rng.randint(-2, 2),
        })
        rows.append((code, _STYLES[i % 2], materials))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    materials = json.loads(row[2])
    return materials["brim_m"] + materials["body_m"]


def limit(n):
    return None
