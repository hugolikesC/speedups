"""Differential checks and an offline compression experiment for event windows."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys


def load(name, filename):
    spec = spec_from_file_location(name, filename)
    if spec is None or spec.loader is None:
        raise ValueError("Expected a Python module")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(job):
    kind, rows, records, batches = job
    state = list(records)

    def snapshot():
        if kind == "log":
            active = {i for i, (severity, muted) in enumerate(state)
                      if severity >= 3 and not muted}
            return bytes(int(sum(i in active for i in row) >= 8) for row in rows)
        if kind == "kit":
            grams = []
            for gross, tare, units in state:
                whole, extra = divmod(gross - tare, units)
                grams.append(whole + int(extra != 0))
            return tuple(sum(q * grams[i] for i, q in enumerate(row)) for row in rows)
        if kind == "light":
            return tuple(bytes(sum(q * state[i][ch] for i, q in enumerate(row)) // 256
                               for row in rows) for ch in range(3))
        raise ValueError(kind)

    replies = [snapshot()]
    for batch in batches:
        for key, record in batch:
            state[key] = record
        replies.append(snapshot())
    return tuple(replies)


def compare(got, wanted, location):
    if type(got) is not type(wanted):
        raise AssertionError((location, type(got), type(wanted)))
    if isinstance(wanted, tuple):
        if len(got) != len(wanted):
            raise AssertionError((location, len(got), len(wanted)))
        for j, (x, y) in enumerate(zip(got, wanted)):
            compare(x, y, location + (j,))
    elif got != wanted:
        raise AssertionError((location, got, wanted))


def _flag(record):
    return record[0] >= 3 and not record[1]


def _label(on):
    return (3 if on else 2, False)


def coalesce(job):
    """One category per exact history of committed eligibility, no future guessing."""
    kind, rows, initial, batches = job
    if kind != "log":
        raise ValueError(kind)
    current = list(map(_flag, initial))
    changes = [[] for _ in initial]
    versions = [0]
    commits = 0
    for batch in batches:
        changed = False
        for key, record in dict(batch).items():
            value = _flag(record)
            if value != current[key]:
                current[key] = value
                changes[key].append(commits)
                changed = True
        commits += int(changed)
        versions.append(commits)

    signatures = {}
    mapping = bytearray()
    groups = []
    edits = [[] for _ in range(commits)]
    for i, record in enumerate(initial):
        on = _flag(record)
        profile = on, tuple(changes[i])
        if profile not in signatures:
            group = len(groups)
            signatures[profile] = group
            groups.append(_label(on))
            for j in changes[i]:
                on = not on
                edits[j].append((group, _label(on)))
        mapping.append(signatures[profile])
    if len(groups) < len(initial):
        table = bytes(mapping).ljust(256, b'\0')
        rows = tuple(row.translate(table) for row in rows)
    compact = (kind, rows, tuple(groups), tuple(map(tuple, edits)))
    return compact, tuple(versions)


def exhaustive():
    # One representative for every histogram of length 7, 8 or 9.
    rows = tuple(bytes(a) + b'\1' * b + b'\2' * (n - a - b)
                 for n in (7, 8, 9) for a in range(n + 1) for b in range(n - a + 1))

    def record(mask, i):
        if mask & (1 << i):
            return (3 + i % 2, False)
        return (4, True) if i == 1 else (2, False)

    for initial, middle, last in product(range(8), repeat=3):
        records = tuple(record(initial, i) for i in range(3))
        first = ((1, record(middle ^ 2, 1)),) + tuple(
            (i, record(middle, i)) for i in range(3))
        second = tuple((i, record(last, i)) for i in (2, 1, 0)
                       if (middle ^ last) & (1 << i))
        restore = ((0, record(last ^ 1, 0)), (0, record(last, 0)))
        yield (initial, middle, last), ("log", rows, records, (first, (), second, restore))


def synchronized(k, groups):
    # Every key appears. Every commit toggles one complete group and changes
    # at least its pure window. Mixed windows probe both sides of eight.
    members = [bytes(range(g, k, groups)) for g in range(groups)]
    rows = []
    for g, ids in enumerate(members):
        other = members[(g + 1) % groups]
        rows.append(ids * groups)
        for count in (7, 8):
            rows.append(ids[:count] + (other * groups)[:k-count])
    initial = tuple((4, True) if i % 2 else (2, False) for i in range(k))
    batches = []
    for t in range(k + 1):
        on = (t // groups) % 2 == 0
        batch = tuple((i, (3 + i % 2, False) if on else initial[i])
                      for i in members[t % groups])
        batches.append(batch)
    return "log", tuple(rows), initial, tuple(batches)


def boundaries():
    for kind in ("log", "light", "kit"):
        yield "empty-" + kind, (kind, (), (), ((), ()))
        yield "zero-" + kind, (kind, (b'', b''), (), ((),))
    off, on = _label(False), _label(True)
    yield "short", ("log", (b'', bytes(7)), (off,), (((0, on),),))
    yield "scan", ("log", (bytes(8), bytes(7) + b'\1', b'\1' * 306),
                   (off, on), (((1, off), (0, on)),))
    yield "fixed", ("log", (bytes(8), bytes(7), b'\1' * 256), (on, off), ((), ()))
    yield "settled", ("log", (bytes(8) + b'\1' * 303, b'\1' * 7),
                      (on, off), (((1, on),), ((1, off),), ()))
    for k in (30, 31, 256):
        # Pairwise different histories. Each key crosses its own threshold.
        rows = (bytes(range(k)) * 9, bytes(7) + bytes([k - 1]), bytes(256),
                bytes([k - 1]) * 8, b'', bytes(range(k)) * 7)
        edits = tuple(((i, on),) for i in range(k))
        yield "distinct-" + str(k), ("log", rows, (off,) * k,
                                      edits + (((0, off),), ((0, on),)))
    all_on = tuple((i, on) for i in range(256))
    fillers = tuple(((i, off), (i, (4, False))) if i % 2 else () for i in range(256))
    yield "one-commit", ("log", (bytes(range(256)), bytes(7), b'\xff' * 8),
                         (off,) * 256, (all_on,) + fillers)
    light = (bytes((255, 255, 255)), bytes((255, 0, 1)))
    yield "channel-carries", ("light", (b'\xff\1', b'\1\xff', b'\0\0'), light,
                              (((0, bytes(3)), (1, light[0])), (), ((0, light[0]),)))
    for mass in (256, 257):
        records = ((mass * 3 + 7, 7, 3), (1, 0, 255), (4, 4, 3))
        yield "mass-" + str(mass), ("kit", (b'\xff' * 3, b'\0\1\2'), records,
                                     (((0, (0, 0, 1)),), ((0, records[0]),)))
    max_part = (65543, 8, 1)
    yield "max-kit", ("kit", (b'\xff' * 256,), (max_part,) * 256,
                      (((255, (0, 0, 1)),), ((255, max_part),)))


def run(trial, target):
    # Revisit the saved answers after calls on unrelated inputs.
    saved = []
    jobs = versions = log_jobs = log_versions = 0

    def check(name, job):
        nonlocal jobs, versions, log_jobs, log_versions
        expected = reference(job)
        actual = trial.direct(job), target.improved(job)
        compare(actual[0], expected, (name, "direct"))
        compare(actual[1], expected, (name, "improved"))
        saved.append((name, expected, actual))
        jobs += 1
        versions += len(expected)
        if job[0] == "log":
            compressed, indices = coalesce(job)
            output = target.improved(compressed)
            if type(output) is not tuple or len(output) != len(compressed[3]) + 1:
                raise AssertionError((name, "bad compact reply"))
            restored = tuple(output[i] for i in indices)
            compare(restored, expected, (name, "coalesced"))
            log_jobs += 1
            log_versions += len(expected)
            return compressed, expected

    for name, job in exhaustive():
        check(name, job)
    for name, job in boundaries():
        result = check(name, job)
        if name == "one-commit":
            if len(result[0][3]) != 1:
                raise AssertionError("Failed to remove inert batches")
        if name.startswith("distinct-") and len(result[0][2]) != len(job[2]):
            raise AssertionError("Distinct histories must stay separate")

    for k, groups in ((255, 3), (256, 4)):
        job = synchronized(k, groups)
        compact, expected = check(("synchronized", k), job)
        if (len(compact[2]) != groups or len(compact[3]) != k + 1
                or any(a == b for a, b in zip(expected, expected[1:]))):
            raise AssertionError("Unexpected group or version count")
        # Deterministic work formulas for the two dispatch paths in the
        # reviewed source. Every category changes and all rows have length k.
        volume = sum(map(len, job[1]))
        if k < 256:
            before, after = (k - 1) * volume, (groups - 1) * volume
            unit = "fold selector bytes"
        else:
            before, after = k * volume, groups * volume
            unit = "projected column count bytes"
        print(k, "keys,", groups, "groups,", volume, "event bytes,", unit, before, after)
        print("changed writes", sum(map(len, job[3])), sum(map(len, compact[3])))

    for name, expected, actual in saved:
        for answer in actual:
            compare(answer, expected, (name, "retained"))
    print(jobs, "jobs,", versions, "snapshots per method including retention check")
    print(log_jobs, "log jobs,", log_versions, "snapshots after coalescing")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Pass trial.py and improved.py in that order")
    run(load("original", sys.argv[1]), load("target", sys.argv[2]))
