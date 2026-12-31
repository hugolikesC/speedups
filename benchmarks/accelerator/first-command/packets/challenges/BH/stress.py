"""Mixed command fixtures with simultaneous swaps and signed offsets."""

import json


def _line(value):
    return json.dumps(value, separators=(",", ":")).encode("ascii")


def _batch(label, jobs, answers, end=b"\n", final=True):
    raw = end.join(_line(job) for job in jobs)
    if final:
        raw += end
    expected = None if answers is None else b"".join(_line(a) + b"\n" for a in answers)
    return label, raw, expected


def _step(state, plan, ticks):
    return "step", "", (state, plan, ticks)


def _wide():
    # Each phase moves the first field to the back and adjusts it once.
    # A full turn adds each offset to the original field of the same index.
    ticks = 10**15 - 1
    state = tuple(i - 8 for i in range(16))
    offsets = (1000000, -1000000) + tuple(7 - i for i in range(2, 16))
    plan = []
    for offset in offsets:
        rows = []
        for i in range(16):
            row = tuple(int(j == (i + 1) % 16) for j in range(16))
            rows.append(row + (offset if i == 15 else 0,))
        plan.append(tuple(rows))
    turns, tail = divmod(ticks, 16)
    base = tuple(v + turns * c for v, c in zip(state, offsets))
    answer = base[tail:] + tuple(base[i] + offsets[i] for i in range(tail))
    return _step(state, tuple(plan), ticks), answer


def _full_batch():
    # Turning a signed pair through four quarter turns restores both
    # coordinates. These are the four closed forms in chronological order.
    plan = (((0, -1, 6), (1, 0, -4)),)
    jobs, answers = [], []
    for i in range(128):
        a, b = i - 64, 32 - i
        ticks = i if i < 64 else 10**15 - 127 + i
        phases = ((a, b), (6 - b, a - 4), (10 - a, 2 - b), (4 + b, 6 - a))
        jobs.append(_step((a, b), plan, ticks))
        answers.append(phases[ticks % 4])
    return _batch("quarterturns", jobs, answers, final=False)


def cases():
    horizon = 10**15
    pairing = "sum(x[1]*y[2]+x[3] for x in bins for y in packs if y[0]==x[0])"
    triangle = "sum(2*(i-j+1) for i in range(n) for j in range(i+1))"
    lots = ("sum", pairing, {
        "bins": ((2, 3, 0, -1), (2, 3, 0, -1), (4, -5, 0, 2), (9, 7, 0, 0)),
        "packs": ((2, 0, -2, 0), (2, 0, 4, 0), (4, 0, 3, 0)),
    })
    route = ("walk", "", ((1, 0, 1), (3, -7, 11),
                          ((0, 0), (0, 5), (2, 3), (0, 5), (1, 2))))
    short = ("ranges", triangle, {"n": 4})
    swap = (((0, 1, 5), (1, 0, -2)),)
    once = _step((9, -4), swap, 1)
    mixed = _batch(
        "interleaved",
        (once, lots, route, _step((9, -4), swap, 0), short, _step((9, -4), swap, 3), once),
        ((1, 7), -5, ((0, 0), (1, -5), (1, 7), (1, -5), (1, -4)),
         (9, -4), 40, (4, 10), (1, 7)),
    )

    # Two phases map (a,b,c) to (b-1,c+8,a-3). Six steps therefore
    # add four to each component. The last three or four steps differ.
    state = (1000000, -1000000, 0)
    phases = (((0, 1, 0, 3), (1, 0, 0, -5), (0, 0, 1, 1)),
              ((1, 0, 0, -4), (0, 0, 1, 7), (0, 1, 0, 2)))
    increase = 4 * (horizon // 6)
    pairs = ("sum", pairing, {
        "bins": ((7, 1000000, 0, 1), (7, -1000000, 0, -2)),
        "packs": ((7, 0, 1000000, 0),),
    })
    long_route = ("walk", "", ((1, 0), (1000000, -300000),
                               ((0, horizon), (1, horizon - 1), (0, 0))))
    elapsed = (horizon // 2) * 700000
    long = _batch(
        "phaseorder",
        (("ranges", triangle, {"n": horizon}), _step(state, phases, horizon - 1),
         pairs, long_route, _step(state, phases, horizon)),
        (horizon * (horizon + 1) * (horizon + 2) // 3,
         (increase + 11, increase - 1000006, increase + 999998), -1,
         ((0, elapsed), (0, elapsed - 1000000), (0, 0)),
         (increase + 7, increase + 1000005, increase - 1000004)),
        end=b"\r\n", final=False,
    )

    wide_job, wide_answer = _wide()
    reset = _step((777,), (((0, 1000000),), ((-1, -7),)), horizon)
    drift = _step((123,), (((1, -1000000),),), horizon)
    extremes = _batch(
        "widths", (reset, wide_job, drift, ("walk", "", ((0,), (-1,), ()))),
        ((-1000007,), wide_answer, (123 - 1000000 * horizon,), ()), end=b"\r\n",
    )

    no_offset = _step((1, 2), (((0, 1, 3), (1, 0)),), 1)
    excess = _step((1, 2), (swap[0], ((0, 1, 0), (1, 0, 1000001))), 2)
    negative = _step((9, -4), swap, -1)
    too_many = _step((3,), (((0, 1),),) * 17, 17)
    return (
        mixed, long, extremes, _full_batch(),
        _batch("missingoffset", (once, short, lots, no_offset), None),
        _batch("excessoffset", (route, once, excess), None, end=b"\r\n", final=False),
        _batch("negativeticks", (negative,), None, end=b"\r\n"),
        _batch("excessphases", (too_many,), None, final=False),
    )
