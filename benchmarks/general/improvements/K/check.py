"""Run on two previously inspected, trusted source modules, in the order shown."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from struct import Struct
import sys

import improved as candidate


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


WIDTH = {"departures": 6, "cartons": 8, "signal": 16}


def field_reply(tag, option, row):
    values = [int.from_bytes(row[i:i + 2], "big", signed=tag == "signal")
              for i in range(0, len(row), 2)]
    if tag == "cartons":
        x, y, z, mass = values
        return max(mass, -(-(x * y * z * option) // 1_000_000))
    if tag == "signal":
        adjusted = sorted(v - option for v in values)
        return adjusted[0], adjusted[-1]
    route, departure = values[:2]
    hours, minutes = divmod((departure + option) % 1440, 60)
    label = "{:02}:{:02}  R{:03}  Bay {}".format(hours, minutes, route, row[4])
    return label + ("  late" if row[5] else "")


def reference(payload):
    tag, frames = payload
    w = WIDTH[tag]
    return tuple(tuple(field_reply(tag, option, data[i:i + w])
                       for i in range(0, len(data), w))
                 for option, data in frames)


def exact(want, got, path):
    if type(want) is not type(got):
        raise AssertionError((path, type(want), type(got)))
    if type(want) is tuple:
        if len(want) != len(got):
            raise AssertionError((path, len(want), len(got)))
        for i, pair in enumerate(zip(want, got)):
            exact(*pair, path + (i,))
    elif want != got:
        raise AssertionError((path, want, got))


def sparse():
    pack = Struct(">HHBB").pack
    frames = []
    for flag in (0, 1):
        data = b"".join(pack(i, i + 1200, 8, flag if i % 16 == 0 else 0)
                        for i in range(257))
        frames.append((30, data))
    return "departures", tuple(frames)


def catalogue(tag, ambiguous=False):
    # No single byte identifies all four records. In the ambiguous case
    # even the two-column exclusive-or projection has collisions.
    w = WIDTH[tag]
    rows = [bytes((i, j)) + b"\x03\xe8" * ((w - 2) // 2)
            for i in (0, 1 if ambiguous else 2) for j in (0, 1)]
    frames = tuple((19, b"".join(rows[(k + r + r // 4) % 4] for r in range(256)))
                   for k in range(8))
    return tag, frames


def edges():
    low, high = -(2 ** 31), 2 ** 31 - 1
    for tag, w in WIDTH.items():
        yield "empty stream", (tag, ())
        zero = bytes(w)
        ones = b"\xff" * w
        highbit = b"\x80\0" * (w // 2)
        extremes = zero + ones + highbit + b"\x7f\xff" * (w // 2)
        yield "boundaries", (tag, ((0, b""), (low, extremes), (high, extremes),
                                  (0, extremes), (1440, extremes), (-1, ones),
                                  (low, extremes), (0, b""), (high, b"")))
        rows = [bytes((17 * i + 29 * j) % 256 for j in range(w)) for i in range(93)]
        rows[-5:] = [zero] * 5
        frames = []
        for n in (0, 1, 15, 16, 17, 31, 32, 33, 63, 64, 65, 93):
            frames.append((17, b"".join(rows[:n])))
        for p in (0, 1, 32, 61, 88, 93):
            more = rows[:p] + [zero, ones, zero] + rows[p:]
            frames += [(17, b"".join(more)), (17, b"".join(rows))]
        # Simultaneous insertion, deletion and substitution.
        mixed = rows[:8] + [ones, zero] + rows[8:35] + rows[36:65] + [highbit] + rows[66:]
        for version in (mixed, rows, rows[::-1], [zero] * 93, [zero] * 16, rows):
            data = b"".join(version)
            frames.extend(((17, data), (high, data), (17, bytes(bytearray(data)))))
        yield "resizes", (tag, tuple(frames))
        # Unaligned sequences of w zero difference bytes can straddle two
        # changed rows. Check both dense and sparse runs.
        base = b"".join(rows)
        frames = [(11, base)]
        for stride in (1, 2, 3, 5, 13, 23, 85):
            revised = bytearray(base)
            for k in range(0, len(rows), stride):
                revised[k * w + (0 if (k // stride) % 2 else w - 1)] ^= 127
            frames.extend(((11, bytes(revised)), (11, base)))
        yield "unaligned gaps", (tag, tuple(frames))
        yield "two columns", catalogue(tag)
        yield "ambiguous columns", catalogue(tag, True)
        _, stock = catalogue(tag)
        first = stock[0][1]
        for offsets in ((0,), (2,), (0, 1)):
            changed = bytearray(first)
            for offset in offsets:
                changed[50 * w + offset] ^= 128
            yield "unknown or aliased tag", (tag, stock[:2] + ((19, bytes(changed)), stock[0]))
        singleton = zero * 160
        yield "one column", (tag, ((7, singleton), (7, zero), (7, b""), (7, singleton),
                                  (7, zero * 80 + zero[:-1] + b"\1" + zero * 79)))
        yield "unknown identity mapping", (tag, ((7, singleton), (7, ones * 160)))
        for count in (256, 257):
            population = [i.to_bytes(w, "big") for i in range(count)]
            yield "capacity", (tag, ((2, zero * 288 + b"".join(population)),
                                    (2, b"".join(reversed(population)))))
    yield "seventeen edits", sparse()


def gap_checks():
    # Vary the first and last dirty byte around possible unaligned gaps.
    cases = 0
    for w in WIDTH.values():
        unpack = Struct(f"{w}s").iter_unpack
        blank = bytes(w)
        head = b"\1" + blank[1:]
        tail = blank[1:] + b"\1"
        seen = []

        def decode(records, option):
            rows = [row for row, in records]
            seen.extend(rows)
            return rows

        for interior in product((blank, head, tail), repeat=5):
            seen.clear()
            rows = (head,) + interior + (tail,)
            current = [blank] * len(rows)
            candidate._scatter(blank * len(rows), b"".join(rows), w, unpack,
                               decode, 0, current, 0, len(rows))
            exact(rows, tuple(current), ("gap", cases))
            exact(tuple(r for r in rows if r != blank), tuple(seen), ("dirty", cases))
            cases += 1
    print(cases, "gap patterns checked for exact dirty rows")


def rule_inputs(job):
    tag, frames = job
    layout, rule = candidate._rule(tag)
    count = 0

    def counted(records, option):
        nonlocal count
        items = list(records)
        count += len(items)
        return rule(items, option)

    result = candidate._reports(tag, frames, layout, counted)
    exact(reference(job), result, ("counted", tag))
    return count


def work_checks(visible):
    counts = {}
    for label, job in visible:
        name = label.split()[-1]
        if name not in counts:
            counts[name] = [0, 0]
        counts[name][0] += rule_inputs(job)
        counts[name][1] += sum(len(data) // WIDTH[job[0]] for _, data in job[1])
    for name, (count, total) in counts.items():
        print(name, "rule inputs", count, "of", total, "row occurrences")
    repair = rule_inputs(sparse())
    exact(257 + 17, repair, ("sparse rule inputs",))
    print("257 rows, 17 edits, rule inputs during repair", repair - 257)
    for tag in WIDTH:
        job = catalogue(tag)
        layout, rule = candidate._rule(tag)
        option, data = job[1][0]
        book = candidate._book(data, layout.size, layout.iter_unpack, rule, option)
        if book is None or book[1] is None:
            raise AssertionError("two-column projection missing")
        count = rule_inputs(job)
        exact(4, count, ("dictionary rule inputs", tag))
        print(tag, "8 frames of 256 rows, dictionary rule inputs", count)


def main(paths):
    if len(paths) != 2:
        raise SystemExit("usage: check.py TRIAL.py COMPETITOR.py")
    trial = load("original", paths[0])
    challenge = load("challenge", paths[1])
    methods = (trial.direct, trial.strong, trial.optimized, challenge.competitor, candidate.improved)
    jobs = [(f"seed {seed} {name}", job)
            for seed in (1, 2) for name, job in trial.cases(seed).items()]
    visible = jobs.copy()
    jobs.extend(edges())
    retained = []
    failures = []
    rows = 0
    for index, (label, job) in enumerate(jobs):
        expected = reference(job)
        rows += sum(map(len, expected))
        for method in methods:
            path = (index, label, job[0], method.__name__)
            try:
                reply = method(job)
                exact(expected, reply, path)
            except Exception as exc:
                failures.append((path, repr(exc)))
            else:
                retained.append((expected, reply, path))
    for expected, reply, path in retained:
        try:
            exact(expected, reply, path + ("saved",))
        except Exception as exc:
            failures.append((path, repr(exc)))
    if failures:
        for failure in failures:
            print(failure)
        raise SystemExit(1)
    print(len(jobs), "jobs,", rows, "row occurrences per method,", len(retained),
          "full replies checked and rechecked")
    gap_checks()
    work_checks(visible)


if __name__ == "__main__":
    main(sys.argv[1:])
