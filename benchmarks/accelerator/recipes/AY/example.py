"""Plan sign printing and bench space for a circular garden exhibit."""

from random import Random
from re import compile as compile_pattern


_THEMES = b"ABCDEFGH"
_SIGNS_PER_SHEET = 8


def label():
    return "Garden exhibit signs and bench space on a circular route"


def _block(rng):
    return bytes((rng.choice(_THEMES),)) * rng.randint(8, 20)


def _proposal(rng):
    return b"".join(_block(rng) for _ in range(rng.randint(160, 190)))


def inputs(seed):
    rng = Random(seed)
    supplies = (2600, 20)
    plan = _proposal(rng)
    drafts = [plan]
    for _ in range(23):
        start = rng.randrange(len(plan) + 1)
        remove = rng.randint(0, 22)
        insert = _block(rng) if rng.randrange(4) else b""
        plan = plan[:start] + insert + plan[start + remove:]
        drafts.append(plan)
    alternatives = tuple(_proposal(rng) for _ in range(24))
    return {"local": (supplies, tuple(drafts)), "turnover": (supplies, alternatives)}


def _order(pots, signs, supplies):
    slots_available, sheets_available = supplies
    sheets = (signs + _SIGNS_PER_SHEET - 1) // _SIGNS_PER_SHEET
    slots = pots + signs
    release = signs > 0 and slots <= slots_available and sheets <= sheets_available
    return signs, sheets, slots, release


def direct(payload):
    supplies, drafts = payload
    runs = compile_pattern(rb"(.)\1*").findall
    answers = []
    for plan in drafts:
        signs = len(runs(plan))
        if signs > 1 and plan[0] == plan[-1]:
            signs -= 1
        answers.append(_order(len(plan), signs, supplies))
    return tuple(answers)


def integrated(engine, payload):
    supplies, drafts = payload
    # Zero means no pot yet. Each other state identifies the preceding theme.
    codes = bytearray(256)
    for state, theme in enumerate(_THEMES, 1):
        codes[theme] = state
    row = bytes(codes)
    table = (row,) * (len(_THEMES) + 1)
    weights = tuple(tuple(int(s != dest) for dest in row) for s in range(len(table)))
    scanner = engine.scan(table, weights)

    answers = []
    old = None
    for plan in drafts:
        if old is None:
            last, signs = scanner.apply(plan)
        else:
            a, b, p, q = engine.bounds(old, plan)
            last, signs = scanner.edit(a, b, plan[p:q])
        if signs > 1 and row[plan[0]] == last:
            signs -= 1
        answers.append(_order(len(plan), signs, supplies))
        old = plan
    return tuple(answers)
