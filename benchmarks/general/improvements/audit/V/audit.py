"""Check complete traces and test a bounded alternative for equivalent revisions."""

import importlib.util
from itertools import product
import sys


def load(name, path):
    # Only pass the reviewed sources. Module loading executes top-level code.
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def start(op):
    return 12 if op == "stock" else 0


def step(op, state, event):
    if op == "stock":
        return min(24, max(0, state + event - 128))
    if op == "columns":
        if event in (10, 13):
            return 0
        if event == 8:
            return max(0, state - 1)
        distance = 8 - state % 8 if event == 9 else 1
        return (state + distance) % 128
    if op == "light":
        return int(event >= (88 if state else 168))
    raise ValueError(op)


def trace(op, data):
    state = start(op)
    out = bytearray()
    for event in data:
        state = step(op, state, event)
        out.append(state)
    return bytes(out)


def codec(op):
    """Order classes so every nonempty transition preimage is an interval."""
    if op == "stock":
        states = 25
        representatives = range(104, 153)
        code = bytes(max(104, min(event, 152)) - 104 for event in range(256))
    elif op == "columns":
        states = 128
        representatives = (8, 10, 9, 65)  # backspace, reset, tab, forward
        special = {8: 0, 10: 1, 13: 1, 9: 2}
        code = bytes(special.get(event, 3) for event in range(256))
    elif op == "light":
        states = 2
        representatives = (87, 88, 168)
        code = bytes((v >= 88) + (v >= 168) for v in range(256))
    else:
        raise ValueError(op)
    bounds = []
    for state in range(states):
        groups = {}
        for i, event in enumerate(representatives):
            groups.setdefault(step(op, state, event), []).append(i)
        bounds.append({out: (group[0], group[-1]) for out, group in groups.items()})
    return code, bounds


def prove_intervals(op, model):
    code, bounds = model
    count = 0
    assert max(code) < 128
    for state, row in enumerate(bounds):
        inverse = [None] * (max(code) + 1)
        for out, (lo, hi) in row.items():
            for i in range(lo, hi + 1):
                assert inverse[i] is None
                inverse[i] = out
        for event, symbol in enumerate(code):
            assert inverse[symbol] == step(op, state, event)
            count += 1
    return count


def certificate(op, bounds, history):
    low, high = bytearray(), bytearray()
    before = start(op)
    for after in history:
        lo, hi = bounds[before][after]
        low.append(128 - lo)
        high.append(128 + hi)
        before = after
    return (int.from_bytes(low, "little"), int.from_bytes(high, "little"),
            int.from_bytes(b"\x80" * len(history), "little"))


def accepts(code, proof, data):
    lower, upper, flags = proof
    actual = int.from_bytes(data.translate(code), "little")
    return (lower + actual) & (upper - actual) & flags == flags


def guarded(payload, model):
    """Prototype with one retained trace. All estimates are per job."""
    op, snapshots = payload
    code, bounds = model
    previous = None
    proof = None
    answers = []
    hits = checked = rebuilt = 0
    for data in snapshots:
        if previous is not None and len(data) == len(previous):
            checked += len(data)
            if accepts(code, proof, data):
                hits += 1
                answers.append(previous)
                continue
        current = trace(op, data)
        assert current != previous, "certificate rejected an unchanged history"
        previous = current
        proof = certificate(op, bounds, current)
        rebuilt += len(data)
        answers.append(current)
    return tuple(answers), (hits, checked, rebuilt)


def verify(role, op, answer, expected):
    if type(answer) is not tuple or len(answer) != len(expected):
        raise AssertionError((role, op, "wrong outer type or reply count"))
    for position, (got, want) in enumerate(zip(answer, expected)):
        if type(got) is not bytes or got != want:
            stop = min(len(got), len(want)) if type(got) is bytes else 0
            n = next((i for i in range(stop) if got[i] != want[i]), stop)
            raise AssertionError((role, op, "snapshot", position, "event", n,
                                  "expected", want[n:n+8], "received",
                                  got[n:n+8] if type(got) is bytes else type(got)))


def full_coverage(op):
    """Drive every state through every possible input byte in a cold scan."""
    raw = bytearray()
    if op == "columns":
        for event in range(256):
            if event in (8, 9, 10, 13):
                for column in range(128):
                    raw.extend(b"\n" + b"." * column + bytes((event,)))
            else:
                # Any 128 consecutive advances visit every incoming column.
                raw.extend(bytes((event,)) * 128)
    elif op == "stock":
        for state in range(25):
            for event in range(256):
                raw.extend((0, 128 + state, event))
    else:
        for force in (0, 255):
            for event in range(256):
                raw.extend((force, event))
    history = trace(op, raw)
    visits = set(zip(bytes((start(op),)) + history, raw))
    assert len(visits) == {"columns": 128, "stock": 25, "light": 2}[op] * 256
    return (bytes(raw),)


def tiny_jobs(op):
    alphabet = {"stock": (0, 104, 115, 128, 140, 152, 255),
                "columns": (8, 9, 10, 13, 65), "light": (87, 88, 167, 168)}[op]
    words = [bytes(p) for n in range(3) for p in product(alphabet, repeat=n)]
    # A fresh memo for every ordered pair forces both splice directions.
    # Restore the older raw input before a third, longer revision.
    for a, b in product(words, repeat=2):
        yield (a, b, a, b + b"\0" + a, b)


def difficult_jobs(op):
    # Distinct raw values mapping to the same transition belong in the
    # history around a length change and around a memo restoration.
    if op == "stock":
        templates = ((128, 131, 128, 255), (0, 255, 128, 128),
                     (128, 118, 128, 116), (104, 150, 129, 105))
        twin = (0, 104)
    elif op == "columns":
        templates = ((10, 65, 65, 8), (10, 9, 9, 8),
                     (10, 65, 9, 10), (65, 8, 65, 9))
        twin = (10, 13)
    else:
        templates = ((87, 168, 88, 87), (168, 87, 167, 168))
        twin = (168, 255)

    for x, y, neutral, obstacle in templates:
        for n in (0, 1, 7, 8, 9, 15, 16, 17, 30, 31, 32, 33, 39, 40, 41,
                  63, 64, 65, 72, 127, 128, 129, 255, 257):
            run = bytes((neutral,)) * n
            left = bytes((x,))
            right = bytes((y,))
            tail = bytes((obstacle,)) + run + bytes((obstacle,)) + run
            first = left + run + left + tail
            second = right + run + right + tail
            # One short repair, separated edits, deletion without insertion,
            # aligned suffixes and convergence after a failed bulk guard.
            yield (first, right + run + left + tail, second,
                   bytes((twin[0],)) + tail, bytes((twin[1],)) + tail,
                   second, run + right + tail, left + run + right + tail,
                   first, left + tail, tail, b"", b"", tail, first)
    zeros = {"stock": 0, "columns": 65, "light": 0}[op]
    z = bytes((zeros,))
    yield (z, z * 145, z * 17, b"", z * 129, z * 100, z * 145, z, b"")


def revisions(op, spacing, mode, count=33, blocks=64):
    """Make distinct edits that either preserve every output or alternate."""
    if op == "stock":
        # End each block at 12, jump to capacity, then stay there.
        first, second, middle, final, change = (140, 152), (128, 129), 128, 116, 128
    elif op == "columns":
        # At column zero, a backspace has the same effect as a reset.
        first, second, middle, final, change = (8, 10), (8, 10), 65, 10, 65
    else:
        # In dim mode, a hold and a dim command both leave the lamp dim.
        first, second, middle, final, change = (87, 88), (87, 88), 168, 87, 168

    data = bytearray()
    for _ in range(blocks):
        data.extend((first[0], second[0]))
        data.extend(bytes((middle,)) * (spacing - 3))
        data.append(final)
    data.append(first[0])
    pages = []
    for revision in range(count):
        if mode == "alternating":
            data[0] = change if revision % 2 else first[0]
        else:
            if mode == "scattered":
                for i in range(0, len(data), spacing):
                    data[i] = first[revision % 2]
            # Adjacent Gray codes differ at just one extra location.
            word = revision ^ (revision >> 1)
            for i in range(word.bit_length() + 1):
                data[spacing * i + 1] = second[(word >> i) & 1]
        pages.append(bytes(data))
    return tuple(pages)


def report(op, docs, mode, spacing, model, result, counts):
    classes = [raw.translate(model[0]) for raw in docs]
    distinct = set(classes)
    assert len(distinct) == (2 if mode == "alternating" else len(docs))
    hits, checked, rebuilt = counts
    repair_positions = []
    if mode == "alternating":
        assert len(set(result)) == 2 and hits == 0
    else:
        assert len(set(result)) == 1 and hits == len(docs) - 1
        for a, b in zip(classes, classes[1:]):
            changes = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
            if mode == "sparse":
                assert len(changes) == 1
                repair_positions.append(1)
            else:
                assert changes[0] == 0 and changes[-1] == len(a) - 1
                assert len(changes) == 66
                gaps = [j - i - 1 for i, j in zip(changes, changes[1:])]
                assert max(gaps) == spacing - 1
                # All post-event states agree. At every selected gap the
                # reviewed repair stops immediately, without propagation.
                repair_positions.append(len(a) - sum(g for g in gaps if g >= 16))
        assert len(set(repair_positions)) == 1
    print(op, mode, spacing, len(docs), len(docs[0]), len(distinct),
          sum(map(len, distinct)), len(set(result)), len(set(map(id, result))),
          repair_positions[0] if repair_positions else "-", hits, checked, rebuilt)


def main():
    if len(sys.argv) != 3:
        raise SystemExit("Expected trial.py then improved.py")
    direct = load("original_traces", sys.argv[1]).direct
    improved = load("reviewed_traces", sys.argv[2]).improved
    saved = []
    jobs = snapshots = events = covered = small = difficult = 0

    def compare(op, docs, model, retain=True):
        nonlocal jobs, snapshots, events
        payload = op, docs
        expected = tuple(trace(op, raw) for raw in docs)
        original = direct(payload)
        candidate = improved(payload)
        alternative, counts = guarded(payload, model)
        for role, answer in (("direct", original), ("improved", candidate),
                             ("intervals", alternative)):
            verify(role, op, answer, expected)
            if retain:
                saved.append((role, op, answer, expected))
        jobs += 1
        snapshots += len(docs)
        events += sum(map(len, docs))
        return candidate, counts

    print("op mode spacing docs length keys key_bytes histories objects "
          "repair_positions_per_revision guard_hits checked_bytes rebuilt_bytes")
    for op in ("stock", "columns", "light"):
        model = codec(op)
        covered += prove_intervals(op, model)
        compare(op, (), model)
        compare(op, full_coverage(op), model)
        for docs in tiny_jobs(op):
            compare(op, docs, model, retain=False)
            small += 1
        for docs in difficult_jobs(op):
            compare(op, docs, model)
            difficult += 1
        for mode, spacing in (("sparse", 16), ("scattered", 16),
                              ("scattered", 17), ("alternating", 16)):
            docs = revisions(op, spacing, mode)
            result, counts = compare(op, docs, model)
            report(op, docs, mode, spacing, model, result, counts)
    for role, op, answer, expected in reversed(saved):
        verify(role, op, answer, expected)
    print("jobs", jobs, "snapshots", snapshots, "events", events,
          "pairs", small, "boundary_jobs", difficult, "state_event_pairs", covered,
          "retained_reply_tuples", len(saved))
    print("passed")


if __name__ == "__main__":
    main()
