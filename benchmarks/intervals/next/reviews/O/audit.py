"""Independent replay of two editable display timelines. Use trusted modules only."""

from importlib.util import module_from_spec, spec_from_file_location
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Opaque:
    __slots__ = ("fields",)
    __hash__ = None

    def __init__(self, *fields):
        object.__setattr__(self, "fields", fields)

    def forbidden(*args):
        raise AssertionError("opaque value inspected")

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = forbidden
    __setattr__ = __delattr__ = __bool__ = forbidden
    __iter__ = __getitem__ = __repr__ = forbidden


def overlay(a, b):
    """Keep the latest writes to each display field and count every chime."""
    if a is None or b is None:
        return b if a is None else a
    x, y, bells = a.fields
    u, v, extra = b.fields
    caption = x if u is None else u
    stamp = y if v is None else v
    if not extra and type(caption) is type(x) and caption == x and stamp == y:
        return a
    if not bells and type(caption) is type(u) and caption == u and stamp == v:
        return b
    return Opaque(caption, stamp, bells + extra)


def reader(states):
    # Modes 0 to 3 are write masks for caption and stamp. Mode 4 alternates
    # fields, mode 5 rings a chime and a missing advance resets the clock.
    def scan(piece, offset, phase):
        if type(piece) is not tuple or not piece:
            raise AssertionError("invalid scan piece")
        caption = stamp = None
        bells = 0
        for i, item in enumerate(piece, offset):
            mode, label, advance = item.fields
            mask = 1 << (phase % 2) if mode == 4 else mode
            if mode == 5:
                bells += 1
            else:
                if mask & 1:
                    caption = label
                if mask & 2:
                    stamp = states * i + phase
            phase = 0 if advance is None else (phase + advance) % states
        if caption is None and stamp is None and not bells:
            return phase, None
        return phase, Opaque(caption, stamp, bells)
    return scan


def tagged(*fields):
    return tuple((type(x), x) for x in fields)


def oracle(data, states, op, a, b, start=0):
    # Build entry phases, then inspect last writes backwards without using overlay.
    if op == "query":
        visits, end = [], start
        bells = sum(item.fields[0] == 5 for item in data[a:b])
        for i in range(a, b):
            visits.append((i, end))
            shift = data[i].fields[2]
            end = (end + shift) % states if shift is not None else 0
    else:
        shift = data[a].fields[2]
        bells = b if data[a].fields[0] == 5 else 0
        if shift is None:
            # Every visit after the first sees phase zero.
            visits = [(a, start), (a, 0)][:b]
            end = 0 if b else start
        else:
            # A full turn of the clock covers every reachable phase.
            visits = [(a, (start + j * shift) % states)
                      for j in range(max(0, b - states), b)]
            end = (start + b * shift) % states
    caption = stamp = None
    for i, phase in reversed(visits):
        mode, label, _ = data[i].fields
        if caption is None and (mode in (1, 3) or mode == 4 and phase % 2 == 0):
            caption = label
        if stamp is None and (mode in (2, 3) or mode == 4 and phase % 2 == 1):
            stamp = states * i + phase
    fields = tagged(caption, stamp, bells)
    if caption is None and stamp is None and not bells:
        fields = None
    return end, fields


def snapshot(reply):
    if reply is None:
        return None
    if type(reply) is not tuple or len(reply) != 2 or type(reply[0]) is not int:
        raise AssertionError("bad reply structure or phase type")
    phase, value = reply
    if value is None:
        return phase, None
    if type(value) is not Opaque:
        raise AssertionError("bad contribution type")
    return phase, tagged(*value.fields)


def ordinary():
    # A mix of clock advances, stationary labels, alternating writes and resets.
    data = [Opaque(i % 6, ("Gate", False, 0, "入場")[i % 4], i % 4) for i in range(93)]
    data[:7] = (Opaque(3, "A", 6), Opaque(1, 0, 1), Opaque(4, "B", 3),
                Opaque(4, True, None), Opaque(1, False, None), Opaque(0, "hold", 2),
                Opaque(5, "chime", 0))
    ops = [("query", 0, 93), ("query", 2, 92, 7), ("query", 93, 93, 11)]
    for start in (0, 5, 11):
        for i in range(7):
            for count in (0, 1, 2, 3, 4, 7, 8, 2**62, 2**62 + 3, 2**63 - 1):
                ops.append(("repeat", i, count, start))
    # Preview successive durations, then revisit one across an exact-cache flush.
    ops.extend(("repeat", 2, seconds, 7) for seconds in range(2, 263))
    ops.append(("repeat", 2, 3, 7))
    # Cycle through distinct positions before returning to an old run.
    ops.extend(("repeat", i, 5, i % 12) for i in range(71))
    ops.append(("repeat", 0, 2**62 + 3, 5))
    for turn in range(24):
        q, i = turn % 12, 3 * turn
        edits = ((i, data[4]), (i + 7, data[1]), (i, data[(turn + 2) % 6]))
        section = ("query", i, i + 19, q)
        step = ("repeat", i, 17, q)
        ops.extend([section, step, ("replace", edits), step, section,
                    ("query", i, i + 13, q), ("query", 0, 93, q)])
        if turn in (7, 17):
            ops.extend([("clear",), section, step])
    return tuple(data), 12, 7, ops


def overlap():
    # Partial writes initially agree with the most recent complete caption.
    blank = Opaque(0, "hold", 0)
    full = Opaque(3, "open", 0)
    data = [blank] * 211
    for pos in (0, 31, 63, 79, 95, 96, 127, 130, 168, 210):
        data[pos] = full
    for pos in (47, 109, 150):
        data[pos] = Opaque(1, "open", 0)

    def windows(*origins):
        return [("query", k + i, min(len(data), k + i + 64 - i % 17))
                for k in origins for i in range(64)]

    long = [("query", 3, 211), ("query", 2, 210), ("query", 1, 209)]
    probes = [("query", 31, 48), ("query", 32, 48), ("query", 96, 110),
              ("query", 97, 110), ("query", 16, 80), ("query", 64, 80), ("query", 79, 80),
              ("query", 0, 96), ("query", 0, 80), ("query", 0, 211),
              ("query", 112, 211), ("repeat", 79, 2**63 - 1)]
    ops = windows(0, 64, 128) + long + probes
    # Block ending at 80 changes, but the later write at 95 masks it.
    ops.append(("replace", ((79, blank), (210, blank), (79, Opaque(3, False, 0)))))
    ops.extend(probes)
    ops.append(("replace", ((95, blank),)))
    ops.extend(probes)
    ops.append(("replace", ((79, Opaque(3, 0, 0)),)))
    ops.extend(probes)
    ops.extend(windows(0, 64))

    # Force a fresh composite late in two formerly selective windows.
    ops.append(("replace", ((127, blank), (118, Opaque(1, "close", 0)))))
    ops.extend([("query", 56, 120), ("query", 96, 120), *windows(0, 64),
                ("query", 0, 64), ("query", 56, 120), ("query", 96, 120)])
    ops.extend([("clear",), *long, *windows(0, 64)])
    for command in (Opaque(2, "stamp", 0), blank, full):
        ops.append(("replace", ((119, command),)))
        ops.extend([("query", 56, 120), ("query", 96, 120), ("query", 118, 120),
                    ("query", 7, 125), ("repeat", 119, 2**61 + 1)])
    # A 65-item request may have no full 64-item block. Repair is still due
    # when the next aligned request exposes the changed leaves.
    ops.extend([("replace", ()), ("clear",), ("replace", ((210, full),)),
                ("query", 0, 211), ("query", 0, 128), ("replace", ((96, blank), (119, blank))),
                ("query", 45, 110), ("query", 0, 128), ("query", 13, 200), *probes])
    return tuple(data), 1, 64, ops


def run(base, make, case):
    items, states, width, ops = case()
    args = items, reader(states), overlay, None
    ref = base(*args, states=states, width=width)
    new = make(base, *args, states=states, width=width)
    data = list(items)
    saved = []
    counts = dict(query=0, repeat=0, replace=0, clear=0)
    for step, (op, *params) in enumerate(ops, 1):
        counts[op] += 1
        expected = None
        if op == "replace":
            for i, item in params[0]:
                data[i] = item
        elif op != "clear":
            expected = oracle(data, states, op, *params)
        for name, engine in (("reference", ref), ("candidate", new)):
            where = f"{case.__name__} step {step} {op} {name}"
            try:
                answer = getattr(engine, op)(*params)
                got = snapshot(answer)
            except Exception as error:
                raise AssertionError(f"{where} raised {type(error).__name__}") from error
            if got != expected:
                raise AssertionError(f"{where} expected {expected!r}, got {got!r}")
            if expected is not None:
                saved.append((answer, expected, where))
    for answer, expected, where in saved:
        if snapshot(answer) != expected:
            raise AssertionError(f"saved reply changed at {where}")
    print(case.__name__, len(ops), counts, len(saved) // 2, "retained replies per evaluator")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("supply interval.py and candidate.py in that order")
    base = load("reference_interval", sys.argv[1]).Interval
    make = load("candidate_interval", sys.argv[2]).make
    for scenario in (ordinary, overlap):
        run(base, make, scenario)
    print("PASS on two timelines. Other callback laws and larger tables remain untested.")
