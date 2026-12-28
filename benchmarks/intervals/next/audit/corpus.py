"""Valid deterministic command traces and strict validation of replay documents."""
from random import Random
from oracle import LAWS, MAX

SEEDS = (709617, 401293)


def need(ok, message="invalid witness"):
    if not ok:
        raise ValueError(message)


def number(x, high, low=0):
    need(type(x) is int and low <= x <= high)


def validate(case):
    need(type(case) is dict and set(case) == {"law", "width", "states", "salt", "lanes", "items", "ops"})
    need(case["law"] in LAWS)
    number(case["width"], 512, 1)
    number(case["states"], 257, 1)
    number(case["salt"], 31)
    number(case["lanes"], 2, 1)
    items = case["items"]
    need(type(items) is list and len(items) <= 2048)
    for item in items:
        number(item, 11)
    n = len(items)
    need(type(case["ops"]) is list and len(case["ops"]) <= 256)
    for call in case["ops"]:
        need(type(call) is list and len(call) >= 2)
        lane, op, *args = call
        number(lane, case["lanes"]-1)
        if op == "clear":
            need(not args)
        elif op == "edit":
            need(len(args) == 1 and type(args[0]) is list and len(args[0]) <= 2048)
            for edit in args[0]:
                need(type(edit) is list and len(edit) == 2)
                number(edit[0], n-1)
                number(edit[1], 11)
        else:
            need(op in ("query", "repeat") and len(args) in (2, 3))
            if op == "query":
                number(args[0], n)
                number(args[1], n, args[0])
            else:
                number(args[0], n-1)
                number(args[1], MAX)
            if len(args) == 3:
                number(args[2], case["states"]-1)


def trace(rng, law, n, width, states, directed=False):
    lanes = 2 if n and states < 200 else 1
    items = [rng.randrange(12) for _ in range(n)]
    q, r, e = "query", "repeat", "edit"
    ops = [[0, q, 0, n], [0, q, n, n, states-1], [0, e, []], [0, "clear"]]
    if n:
        pivot = min(width, n-1)
        ops += [[0, q, 0, n, states-1], [0, q, 0, n], [0, q, 1, n], [0, q, 0, n-1],
                [0, r, pivot, 0], [0, r, pivot, 1, states-1], [0, r, pivot, 65]]
        if lanes == 2:
            ops += [[1, q, 0, n], [1, r, pivot, 65], [1, q, 1, n]]
        if directed:
            # Each triple has a real overwrite followed by a same-value assignment.
            for v in (1, 2, 3, 4, 0):
                ops += [[0, e, [[n-1, 9], [n-1, v], [n-1, v]]],
                        [0, q, 0, n], [0, r, n-1, 9]]
            if states < 200:
                ops += [[0, r, pivot, MAX, states-1], [0, e, [[pivot, 7]]],
                        [0, r, pivot, MAX, states-1], [0, "clear"], [0, r, pivot, 1 << 62]]
            if lanes == 2:
                ops += [[1, q, 0, n], [1, r, pivot, 65]]
            ops += [[0, e, [[i, (i+3) % 12] for i in range(n)]], [0, q, 0, n]]
        else:
            for _ in range(32):
                lane, mode, state = rng.randrange(lanes), rng.randrange(12), rng.randrange(states)
                if mode == 0:
                    ops.append([lane, "clear"])
                elif mode < 4:
                    j = rng.randrange(n)
                    edits = [[j, rng.randrange(12)] for _ in range(2)]
                    edits += [[rng.randrange(n), rng.randrange(12)] for _ in range(rng.randrange(8))]
                    ops.append([lane, e, edits])
                elif mode < 8:
                    size = rng.choice([0, 1, 2, 3, 7, 8, 15, 16, 63, 64, 129, 257, MAX])
                    ops.append([lane, r, rng.randrange(n), size, state])
                else:
                    lo = rng.randrange(n+1)
                    hi = min(n, lo + rng.choice([0, 1, width-1, width, 2*width, n, rng.randrange(n)]))
                    ops.append([lane, q, lo, hi, state])
        ops += [[0, q, 0, n], [0, r, pivot, 65], [0, q, pivot, n]]
    return dict(law=law, width=width, states=states, salt=rng.randrange(32),
                lanes=lanes, items=items, ops=ops)


def cases():
    rng = Random(8819)
    for args in (("last", 0, 128, 1), ("last", 1, 128, 1), ("last", 257, 128, 1),
                 ("bands", 17, 3, 257), ("bands", 513, 64, 7), ("bands", 129, 1, 1),
                 ("dye", 65, 8, 3), ("dye", 7, 256, 5), ("dye", 255, 127, 1)):
        yield trace(rng, *args, directed=True)
    for seed in SEEDS:
        rng = Random(seed)
        for i in range(9):
            width = rng.choice((1, 2, 3, 5, 16, 32, 65, 128))
            n = max(1, width*rng.choice((1, 2, 4, 8)) + rng.randrange(-1, 2))
            yield trace(rng, LAWS[i % 3], n, width, rng.choice((1, 2, 5, 11)))
