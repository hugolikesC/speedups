"""Check complete immutable previews against independent scalar models."""

import importlib.util
import sys
from itertools import product


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def layout(words, width, indent):
    """Build whole lines, putting each triggering word on its new line."""
    if not words:
        return (0,)
    ends = [0] if words[0] >= width else []
    i = 0
    while i < len(words):
        occupied = words[i] + (indent if ends else 0)
        i += 1
        while i < len(words) and words[i] + 1 <= width - occupied:
            occupied += words[i] + int(occupied != 0)
            i += 1
        ends.append(i)
    return tuple(ends)


def schedule(jobs, workers, extra):
    free = [0] * workers
    if extra is not None:
        free.append(extra)
    pairs = []
    for arrival, duration in jobs:
        worker = free.index(min(free))
        free[worker] = max(arrival, free[worker]) + duration
        pairs.append((worker, free[worker]))
    return tuple(pairs)


def rounded(n, d):
    q, r = divmod(n, d)
    return q + int(2 * r >= d)


def gray(strip, levels, offset, feedback):
    carry = 0
    values = []
    for pixel in strip:
        x = pixel + offset + carry
        clipped = max(0, min(x, 255))
        code = rounded(clipped * levels, 255)
        value = rounded(code * 255, levels)
        carry = ((x - value) * feedback) // 8
        values.append(value)
    return bytes(values)


def oracle(payload):
    kind, data, settings, edits = payload
    answers = []
    for field, value in edits:
        settings = settings[:field] + (value,) + settings[field + 1:]
        choice = settings[settings[0] + 1]
        if kind == "servers":
            extra = settings[settings[0] + 5] if settings[4] else None
            answer = schedule(data, choice, extra)
        elif kind == "lines":
            answer = layout(data, choice, (0, settings[5], settings[6])[settings[4]])
        else:
            offset = settings[5] if settings[4] else 0
            feedback = settings[7] if settings[6] else 0
            answer = gray(data, choice, offset, feedback)
        answers.append(answer)
    return tuple(answers), settings


def interval(words, width, indent):
    """Certify all widths taking this exact sequence of admission decisions."""
    lower = 0
    upper = None
    used = 0
    ends = []
    for i, size in enumerate(words):
        need = used + 1 + size
        if width >= need:
            lower = max(lower, need)
            used += size + int(used != 0)
        else:
            upper = need - 1 if upper is None else min(upper, need - 1)
            ends.append(i)
            used = indent + size
    return lower, upper, tuple(ends) + (len(words),)


def demonstration(payload):
    """Two independent refinements, using scalar evaluation on a miss."""
    kind, data, initial, edits = payload
    state = list(initial)
    saved = {}
    results = []
    builds = 0
    for field, value in edits:
        state[field] = value
        selected = state[state[0] + 1]
        if kind == "lines":
            indent = state[4 + state[4]] if state[4] else 0
            record = saved.get(indent)
            if (record is None or selected < record[0]
                    or (record[1] is not None and selected > record[1])):
                record = interval(data, selected, indent)
                saved[indent] = record
                builds += 1
            result = record[2]
        elif kind == "gray":
            key = (min(selected, 255), state[5] if state[4] else 0,
                   state[7] if state[6] else 0)
            if key not in saved:
                saved[key] = gray(data, *key)
                builds += 1
            result = saved[key]
        else:
            raise ValueError(kind)
        results.append(result)
    return (tuple(results), tuple(state)), builds


def exact(left, right):
    if type(left) is not type(right):
        return False
    if type(right) is tuple:
        return (len(left) == len(right)
                and all(exact(a, b) for a, b in zip(left, right)))
    return left == right


def mismatch(method, payload, got, expected):
    # Isolate the first wrong output and retain a complete replayable job.
    if type(got) is tuple and len(got) == 2 and type(got[0]) is tuple:
        for pos, (actual, desired) in enumerate(zip(got[0], expected[0])):
            if not exact(actual, desired):
                raise AssertionError((method, "preview", pos, payload, actual, desired))
    raise AssertionError((method, "result", payload, got, expected))


def compare(f, name, job, expected):
    try:
        answer = f(job)
    except Exception as exc:
        raise AssertionError((name, job, repr(exc))) from exc
    if not exact(answer, expected):
        mismatch(name, job, answer, expected)
    return answer


def line_cases():
    for n in range(5):
        for words in product((1, 2, 3), repeat=n):
            longest = max(words, default=1)
            initial = (0, longest, 20, 24, 0, 1, 2)
            edits = []
            for style in range(3):
                edits.append((4, style))
                edits.extend((1, width) for width in range(longest + style, 18))
            edits.extend(((0, 2), (6, 0), (1, 18), (0, 0), (0, 0), (4, 0)))
            yield "small lines", ("lines", words, initial, tuple(edits))
    for words in ((15,) * 7, (15,) * 6 + (16,), (15, 31, 47, 63) * 3,
                  (31, 34, 37, 40) * 4, (63, 127, 191, 255) * 2):
        width = max(words) + 2
        state = (0, width, width, width, 1, 2, 0)
        edits = tuple((1, width + (j * 17) % 97) for j in range(97))
        yield "unit boundaries", ("lines", words, state, edits)
    words = (63,) * 256 + (64,)
    state = (0, 64, 100, 128, 0, 0, 0)
    adjacent = tuple((1, w) for w in range(64, 127))
    yield "coprime", ("lines", words, state, adjacent)
    alternating = ((1, 126), (1, 127)) * 24
    yield "oscillation", ("lines", words, state, alternating)


def server_cases():
    state = (0, 1, 2, 3, 0, 0, 0, 0)
    changes = []
    for pool in range(3):
        changes.extend(((0, pool), (4, 0), (4, 1)))
        changes.extend((5 + pool, t) for t in (0, 2, 1, 3, 6, 5, 4, 0))
    changes.extend(((0, 0), (1, 2), (5, 1), (5, 1), (4, 0), (2, 7)))
    edits = tuple(changes)
    jobs = ((0, 0), (0, 1), (0, 3), (1, 0), (1, 1), (3, 1))
    for n in range(5):
        for seq in product(jobs, repeat=n):
            if all(a[0] <= b[0] for a, b in zip(seq, seq[1:])):
                yield "short schedules", ("servers", seq, state, edits)
    starts = tuple((5, (i * 37) % 97 + 4) for i in range(97))
    yield "late arrivals", ("servers", ((0, 4), (0, 2)), (0, 1, 2, 3, 1, 1, 0, 0),
                            starts)
    yield "tied fork", ("servers", ((0, 6), (0, 6), (3, 0), (6, 2), (6, 0), (9, 1)),
                        (0, 2, 3, 4, 1, 0, 1, 2),
                        tuple((5, t) for t in (6, 0, 5, 4, 2, 1, 3, 7, 8)))


def tone_cases():
    ramp = bytes(range(256))
    state = (0, 1, 17, 255, 0, 0, 0, 0)
    yield "all curves", ("gray", ramp, state, tuple((1, j) for j in range(1, 261)))
    for levels in (1, 2, 7, 254, 255, 257):
        for feedback in (0, 1, 4, 7, 8):
            state = (0, levels, 17, 255, 1, 0, 1, feedback)
            edits = tuple((5, x) for x in (-255, -254, -33, -32, -1, 0, 1, 32, 33, 254, 255))
            edits += ((5, -9), (0, 1), (4, 0), (6, 0), (0, 2), (7, 4), (6, 1))
            yield "clipping", ("gray", ramp[::-1], state, edits)
    for length in (0, 3071, 3072, 3073):
        data = ((ramp + ramp[::-1]) * 7)[:length]
        state = (0, 3, 253, 255, 1, 32, 1, 7)
        edits = ((5, 32), (5, -32), (5, -33), (0, 1), (5, 32),
                 (0, 2), (5, 0), (7, 8), (0, 0), (5, -1), (5, 1))
        yield "transition boundary", ("gray", data, state, edits)
    state = (0, 255, 7, 12, 1, 16, 1, 7)
    yield "equivalent curves", ("gray", ramp * 12, state,
                                tuple((1, j) for j in range(255, 319)))


def cases():
    for stream in (line_cases, server_cases, tone_cases):
        for label, job in stream():
            yield label, job
            if label in ("coprime", "tied fork", "equivalent curves"):
                yield "empty edits", (*job[:3], ())


def main(direct, improved):
    counts = {k: [0, 0] for k in ("lines", "servers", "gray")}
    saved = []
    splits = 0
    demo_count = 0
    examples = {"coprime": 1, "oscillation": 48, "equivalent curves": 1}
    for label, job in cases():
        kind, data, state, edits = job
        expected = oracle(job)
        counts[kind][0] += 1
        counts[kind][1] += len(edits)
        reference = compare(direct, "direct", job, expected)
        tested = compare(improved, "improved", job, expected)
        if kind != "servers":
            result, builds = demonstration(job)
            if not exact(result, expected):
                mismatch("demonstration", job, result, expected)
            demo_count += 1
            if label in examples:
                if builds != examples[label]:
                    raise AssertionError((label, builds))
                # Only report identity counts. Sharing by value is optional.
                objects = [len({id(x) for x in replies})
                           for replies in (reference[0], tested[0], result[0])]
                print(label, "direct, improved, demonstration objects", objects)
                print(label, "edits", len(edits), "unique replies", len(set(expected[0])),
                      "demonstration builds", builds, "items per build", len(data))
        if label in (*examples, "transition boundary", "tied fork", "late arrivals",
                     "unit boundaries", "empty edits"):
            saved.append((job, reference, tested, expected))
            mid = len(edits) // 2
            first = (kind, data, state, edits[:mid])
            prefix, active = compare(improved, "prefix", first, oracle(first))
            last = (kind, data, active, edits[mid:])
            suffix, final = compare(improved, "suffix", last, oracle(last))
            if not exact((prefix + suffix, final), expected):
                mismatch("split replay", job, (prefix + suffix, final), expected)
            splits += 1
    for job, reference, tested, expected in saved:
        if not exact(reference, expected):
            mismatch("retained direct", job, reference, expected)
        if not exact(tested, expected):
            mismatch("retained improved", job, tested, expected)
    print("batches and previews", counts)
    print("split replays", splits, "saved direct and improved pairs", len(saved),
          "demonstration batches", demo_count)
    print("PASS")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Expected the original and improved program files.")
    main(load("original", sys.argv[1]).direct, load("candidate", sys.argv[2]).improved)
