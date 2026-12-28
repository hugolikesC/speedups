"""Differential and metamorphic checks for final independent interval edits."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(payload):
    """Execute one position at a time, with explicit round-half-up steps."""
    kind, initial, steps = payload
    result = []
    for x, original in enumerate(initial):
        current = original
        for lo, hi, old, u, v in steps:
            if not lo <= x < hi:
                continue
            if kind == "paint":
                shade = (u + v * x) // 256
                whole, remainder = divmod(old * current + (256 - old) * shade, 256)
                current = whole + (remainder >= 128)
            elif kind == "quotes":
                base = current if old else original
                whole, remainder = divmod(base * u, 1000)
                current = whole + (remainder >= 500) + v
            else:
                current = "".join((u, current if old else original, v))
        result.append(current)
    return tuple(result)


def independent_groups(payload):
    """Keep original order inside each connected set of overlapping intervals."""
    kind, initial, steps = payload
    owner = [None] * len(steps)
    groups = []
    stop = -1
    ordered = sorted((a, b, i) for i, (a, b, *_) in enumerate(steps) if a < b)
    for a, b, i in ordered:
        if a >= stop:
            groups.append([])
        stop = max(stop, b)
        owner[i] = len(groups) - 1
    for group, row in zip(owner, steps):
        if group is not None:
            groups[group].append(row)
    return kind, initial, tuple(row for group in groups for row in group)


def compare(tag, expected, actual):
    if type(actual) is not tuple or len(actual) != len(expected):
        raise AssertionError((tag, "output shape", type(actual), len(expected)))
    for i, (want, got) in enumerate(zip(expected, actual)):
        if type(want) is not type(got) or want != got:
            raise AssertionError((tag, "position", i, "expected", want, "received", got))


def tiny(kind):
    ranges = [(lo, hi, old) for lo in range(3)
              for hi in range(lo + 1, 4) for old in (False, True)]
    if kind == "paint":
        initial = (0, 127, 255)
        args = ((10752, 384), (62000, -400), (5120, 257))
        weights = (1, 128, 255)
    elif kind == "quotes":
        initial = (-501, 3, 1499)
        args = ((1500, 9), (701, -8), (-500, 7))
        weights = (True,) * 3
    else:
        initial = ("", "x", "π")
        args = (("<", ""), ("β", "!"), ("", ">"))
        weights = (True,) * 3
    reset = 0 if kind == "paint" else False
    for script in product(ranges, repeat=3):
        steps = tuple((lo, hi, weights[j] if old else reset, *args[j])
                      for j, (lo, hi, old) in enumerate(script))
        yield kind, initial, steps


def limits():
    for kind, value, row in (("paint", 255, (0, 65535, 0)),
                             ("quotes", -17, (False, 1200, -1)),
                             ("format", "α", (False, "", ""))):
        yield kind, (), ((0, 0, *row),)
        yield kind, (value,), ()
        yield kind, (value,), ((0, 0, *row), (1, 1, *row))
    # All 1,000 product residues at the first rounding, near the price bound.
    prices = tuple(range(523000, 524000))
    yield "quotes", prices, ((0, 1000, True, 999, 0),) + ((0, 1000, True, 1000, 0),) * 3
    # Late bound failure must leave the unmodified inputs for scalar replay.
    yield "quotes", prices[:40], ((0, 40, True, 995, 3),) * 6 + ((1, 40, True, 2000, 1),)
    yield "quotes", (1 << 80, -499, -501, 0) * 12, ((0, 48, True, -500, 2),) * 5
    # Last coordinate forces wider packed fields. Test a signed slope at its
    # absolute offset, then dependent blends over only part of the selection.
    start = 65505
    strokes = tuple((start, start + 32, weight, 65000 + start * 800, -800)
                    for weight in (1, 128, 255, 256))
    yield "paint", (17,) * (start + 32), strokes + ((start + 3, start + 23, 99, 8192, 0),)
    yield "paint", (255, 0) * 32, ((0, 64, 127, 0, 800),) * 5 + ((0, 64, 80, 63, -1),)
    # A narrow reset near the start moves the short live prefix. Other
    # resets retire endpoints or create holes inside the packed selection.
    cuts = ((0, 1), (5, 8), (36, 37), (76, 80), (3, 4))
    strokes = tuple((j % 2, 80 - j % 3, 128, 64000, -627) for j in range(8))
    yield "paint", tuple(range(80)), strokes + tuple((a, b, 0, 200, 19) for a, b in cuts)
    yield "format", ("l",) * 40, ((35, 40, True, "X", "x"),
                                  (0, 2, True, "Y", "y"), (1, 4, False, "", "z"),
                                  (2, 8, True, "Q", "q"), (0, 1, False, "A", ""))
    # Two apparently disjoint intervals joined by a third must stay ordered.
    yield "format", ("a", "b", "c", "d"), ((2, 4, True, "1", ""),
                                          (0, 2, True, "2", ""),
                                          (1, 3, True, "3", ""),
                                          (0, 2, True, "4", ""))


def interleaved(kind, width=96, passes=64):
    steps = []
    if kind == "format":
        initial = ("x",) * (width + passes)
    else:
        initial = tuple(range(width + passes))
    for j in range(passes):
        if kind == "format":
            adjust = True, chr(65 + j % 26), chr(97 + j % 26)
            reset = False, "[", "]"
        elif kind == "quotes":
            adjust = True, 997 if j % 2 else 1007, 1
            reset = False, 1100, j
        else:
            adjust = 64 + (j % 3) * 64, 256 * (10 + j), 256
            reset = 0, 2560, 256
        steps.append((0, width, *adjust))
        steps.append((width + j, width + j + 1, *reset))
    return kind, initial, tuple(steps)


def plan_counts(module, payload):
    """Count selected position references, excluding the output and step rows."""
    _, jobs = module._prepare(*payload)
    return len(jobs), sum(len(job[0]) for job in jobs)


def main(trial_path, improved_path):
    trial = load("trial", trial_path)
    candidate = load("candidate", improved_path)
    saved = []

    def verify(job, tag, equivalent=None):
        expected = reference(job)
        if equivalent is not None:
            compare((tag, "reordering"), equivalent, expected)
        direct = trial.direct(job)
        improved = candidate.improved(job)
        compare((tag, "direct"), expected, direct)
        compare((tag, "improved"), expected, improved)
        saved.append((tag, expected, direct, improved))
        return expected

    extra = 0
    for kind in ("paint", "quotes", "format"):
        for j, job in enumerate(tiny(kind)):
            expected = verify(job, (kind, "tiny", j))
            grouped = independent_groups(job)
            if grouped != job:
                verify(grouped, (kind, "grouped tiny", j), expected)
                extra += 1
    print("exhaustive three-operation scripts", len(saved) - extra, "reorderings", extra)
    for j, job in enumerate(limits()):
        expected = verify(job, ("limit", j))
        verify(independent_groups(job), ("grouped limit", j), expected)
    for kind in ("paint", "quotes", "format"):
        job = interleaved(kind)
        grouped = independent_groups(job)
        expected = verify(job, (kind, "interleaved"))
        verify(grouped, (kind, "grouped"), expected)
        print(kind, "(jobs, retained positions)", plan_counts(candidate, job),
              "after grouping", plan_counts(candidate, grouped))
    for tag, expected, direct, improved in saved:
        compare((tag, "saved direct"), expected, direct)
        compare((tag, "saved improved"), expected, improved)
    print("PASS", len(saved), "scripts", 2 * len(saved), "saved tuples rechecked")


if __name__ == "__main__":
    _, trial_path, improved_path = sys.argv
    main(trial_path, improved_path)
