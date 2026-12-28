"""Independent checks for thresholds on immutable replacement histories."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import pairwise, product
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def value(kind, row):
    if kind == "page":
        # Minimum number of ordered lines over all possible final breaks.
        best = [0]
        for end in range(1, len(row) + 1):
            best.append(1 + min(best[i] for i in range(end)
                                if sum(row[i:end]) + end - i - 1 <= 24))
        return best[-1]
    if kind == "dispatch":
        # Each release implies a lower bound on the shift of the entire
        # cumulative duration curve. The largest bound so far is attainable.
        shift = work = 0
        for release, duration, due in row:
            shift = max(shift, release - work)
            work += duration
            if work + shift > due:
                return 0
        return 1
    if kind == "sensor":
        distance = sum(max(x, y) - min(x, y) for x, y in pairwise(row))
        return int(distance >= (len(row) - 1) * 80)
    raise ValueError(kind)


def reference(payload):
    kind, initial, frames = payload
    rows = list(initial)
    output = []
    for edits, target in frames:
        for i, row in edits:
            rows[i] = row
        output.append(sum(value(kind, row) for row in rows) >= target)
    return tuple(output)


def exact(answer, expected):
    return (type(answer) is tuple and all(type(x) is bool for x in answer)
            and answer == expected)


def verify(method, name, payload, expected):
    try:
        result = method(payload)
    except Exception as exc:
        raise AssertionError((name, method.__name__, payload)) from exc
    if not exact(result, expected):
        # Preserve the shortest failing prefix, including type mismatches.
        kind, rows, frames = payload
        for stop in range(len(frames) + 1):
            prefix = kind, rows, frames[:stop]
            got = method(prefix)
            if not exact(got, expected[:stop]):
                raise AssertionError((name, method.__name__, prefix, expected[:stop], got))
        raise AssertionError((name, method.__name__, payload, expected, result))
    return result


def proof_replay(payload, replies):
    """Model a guard using only earlier answers, keeping every write intact."""
    kind, initial, frames = payload
    n = len(initial)
    floor, cap, span = (n, 8*n, 7) if kind == "page" else (0, n, 1)
    low, high = floor, cap
    out = []
    for (edits, target), reply in zip(frames, replies):
        radius = len(edits) * span
        low = max(floor, low - radius)
        high = min(cap, high + radius)
        if target <= low:
            out.append((edits, floor))
        elif target > high:
            out.append((edits, cap + 1))
        else:
            out.append((edits, target))
        # Only now use the answer for this frame to certify later frames.
        if reply:
            low = max(low, target)
        else:
            high = min(high, target - 1)
        assert low <= high
    return kind, initial, tuple(out)


def small_cases():
    # Every binary initial vector of size two. Each of two frames has zero,
    # one or two ordered writes and any of the four decision regions.
    short = (((0, 1, 0),), ((0, 1, 1),))
    writes = tuple(product(range(2), short))
    batches = [batch for m in range(3) for batch in product(writes, repeat=m)]
    alphabet = tuple(product(batches, range(4)))
    for initial in product(short, repeat=2):
        for frames in product(alphabet, repeat=2):
            yield "two frames", ("dispatch", initial, frames)

    # Exhaust every binary dense result vector and threshold through seven
    # slots. Revisit without writes, then change only one of the slots.
    for n in range(1, 8):
        for rows in product((b"\0O", b"\0P"), repeat=n):
            edits = tuple(reversed(tuple(enumerate(rows))))
            for t in range(n + 2):
                frames = ((edits, t), ((), t), (((0, b"\0Q"),), t + 1), ((), t - 1))
                yield "binary refresh", ("sensor", (b"\0\0",) * n, frames)

    # Exhaust short paragraphs on either side of a one-space fit.
    for length in range(1, 5):
        for words in product((1, 11, 12, 13, 24), repeat=length):
            score = value("page", words)
            frames = (((), score), ((), score + 1),
                      (((0, (24,) * 8),), 8), (((0, words),), score + 1))
            yield "page fits", ("page", (words,), frames)


def histories():
    big = 1 << 500
    for kind, zero, one in (
        ("page", (1,), (24,) * 8),
        ("dispatch", ((big, 3, big + 2),), ((big, 3, big + 3),)),
        ("sensor", b"\0O\0", b"\0O\xa0"),
    ):
        yield "empty", (kind, (), ())
        yield "zero rows", (kind, (), tuple(((), t) for t in (-big, 0, 1, big)))
        n = 17
        initial = (one, zero, one, zero) + (zero,) * (n - 4)
        floor, cap = (n, 8*n) if kind == "page" else (0, n)
        # Mix saved prefix positions, the untouched suffix and deferred
        # repeats. The last dense batch misses one slot despite n writes.
        full = tuple((i, zero) for i in range(n))
        partial = full[:-1] + ((0, one),)
        frames = (
            ((), floor + 1),
            (((0, zero), (n-1, one)), big),
            (((3, one), (3, zero)), -big),
            (partial, floor + 2),
            ((), cap),
            (((1, one), (1, zero), (1, one)), floor + 1),
            (((n-1, zero),), floor),
            (tuple(reversed(full)), floor + 1),
            (((n-1, one),), cap + 1),
            (partial, floor + 2),
            ((), floor + 1),
        )
        yield "shadowed writes", (kind, initial, frames)
        # A partial saved prefix with edits both behind and ahead of the
        # cursor, followed by repeated ambiguous decisions near both ends.
        frames = [((), floor + 1)]
        for j in range(35):
            replacements = ((j % n, one), ((n - 1 - j) % n, zero))
            target = (cap + 1, floor + 2, floor + n // 2, cap - 1, floor)[j % 5]
            frames.append((replacements, target))
        yield "moving boundary", (kind, initial, tuple(frames))
    yield "empty schedules", ("dispatch", ((), ((0, 0, 0),)),
                              (((), 2), (((0, ((0, 1, 0),)),), 2)))


def costly(kind, positive, n=32, size=512, cycles=4):
    # The two short leading rows prove the dense answer. Exactly one
    # is then reversed. The new target remains proved by the old answer.
    if kind == "dispatch":
        def row(success, length, offset):
            return tuple((offset + j, 1, offset + j + int(j < length - 1 or success))
                         for j in range(length))
    else:
        def row(success, length, offset):
            return bytes(offset + (j % 2) * (80 if success else 79)
                         for j in range(length + 1))
    initial = tuple(row(not positive, 1, i) for i in range(n))
    dense = tuple((i, row(positive, 1, i) if i < 2 else row(not positive, size, i))
                  for i in range(n))
    edit = ((1, row(not positive, size, n)),)
    targets = (2, 1) if positive else (n - 1, n)
    return kind, initial, ((dense, targets[0]), (edit, targets[1])) * cycles


def count_work(trial, candidate, payload, expected, baseline):
    """Use the reviewed scorer hooks without replacing any module functions."""
    kind, initial, frames = payload
    probes = units = 0
    sensor = kind == "sensor"
    if baseline:
        original, cap = trial._operation(kind)
    else:
        original = candidate._rough if sensor else candidate._feasible

    def counted(row):
        nonlocal probes, units
        probes += 1
        # Every failing schedule in this family misses only the final job.
        units += len(row) - int(sensor)
        return original(row)

    if baseline:
        rows = list(initial)
        result = []
        for edits, threshold in frames:
            for i, row in edits:
                rows[i] = row
            result.append(trial._scan(rows, counted, cap, threshold))
        answer = tuple(result)
    else:
        answer = candidate._decide(initial, frames, counted, 0, 1)
    assert exact(answer, expected)
    return probes, units


def main(trial, candidate):
    batches = decisions = 0
    retained = []

    def compare(name, payload, save=False):
        nonlocal batches, decisions
        expected = reference(payload)
        replay = proof_replay(payload, expected)
        for method, case in ((trial.direct, payload), (candidate.improved, payload),
                             (candidate.improved, replay)):
            result = verify(method, name, case, expected)
            if save:
                retained.append((result, expected))
        batches += 1
        decisions += len(expected)
        return expected, replay

    for name, payload in histories():
        compare(name, payload, True)
    for kind in ("dispatch", "sensor"):
        for positive in (True, False):
            original = costly(kind, positive)
            expected, replay = compare("lost proof", original, True)
            assert expected == (positive,) * 8
            direct = count_work(trial, candidate, original, expected, True)
            actual = count_work(trial, candidate, original, expected, False)
            guard = count_work(trial, candidate, replay, expected, False)
            print(kind, positive, "direct", direct, "submitted", actual, "proof replay", guard)
            assert (direct, actual, guard) == ((12, 12), (136, 63500), (8, 8))
            # Exactly five is the first n where the strict individual probe
            # branch is taken for a one-witness target.
            for n in (2, 4, 5, 9):
                compare("boundary", costly(kind, positive, n, 3, 2))
    for name, payload in small_cases():
        compare(name, payload)
    assert all(exact(got, expected) for got, expected in retained)
    print("passed", batches, "histories", decisions, "decisions", len(retained), "retained tuples")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("supply trial.py and improved.py")
    main(load("trial", sys.argv[1]), load("candidate", sys.argv[2]))
