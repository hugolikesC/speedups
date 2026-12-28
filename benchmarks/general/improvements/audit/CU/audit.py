"""Differential tests for two trusted snapshot evaluators."""
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from sys import argv


def load(name, path):
    spec = spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def rounded(numerator):
    whole, remainder = divmod(numerator, 10000)
    return whole + int(2 * remainder >= 10000)


def evaluate(tag, x, y, z):
    if tag == "price":
        discounted = rounded(10000 * x - x * y)
        return discounted + rounded(discounted * z)
    if tag == "path":
        return "/".join(("", x, y, z)) + ".html"
    if tag == "openings":
        starts = 0
        for i in range(47):
            if all((v >> i) % 4 == 3 for v in (x, y, z)):
                starts += 1 << i
        return starts
    raise ValueError(tag)


def oracle(job):
    tag, rows, frames = job
    return tuple(tuple(evaluate(tag, f[a], f[b], f[c]) for a, b, c in rows)
                 for f in frames)


def verify(name, reply, expected):
    if type(reply) is not tuple or len(reply) != len(expected):
        raise AssertionError((name, "frame type or count"))
    for t, (actual, want) in enumerate(zip(reply, expected)):
        if type(actual) is not tuple or len(actual) != len(want):
            raise AssertionError((name, t, "row type or count"))
        for i, (a, b) in enumerate(zip(actual, want)):
            if type(a) is not type(b) or a != b:
                raise AssertionError((name, t, i, "got", a, type(a), "expected", b, type(b)))


def small_jobs():
    for tag, choices in (("openings", (1, 3, 3 << 46)),
                         ("price", (1, 5000, 10000)),
                         ("path", ("en", "north", "part-2"))):
        states = tuple(product(choices, repeat=3))
        rows = tuple(product(range(3), repeat=3)) + ((1, 0, 1),)
        yield tag, "no frames", (tag, rows, ())
        yield tag, "no rows", (tag, (), ((), ()))
        yield tag, "one frame", (tag, rows, (states[5],))

        # Every ordered state pair occurs consecutively at least once.
        walk = tuple(f for pair in product(states, repeat=2) for f in pair)
        yield tag, "all triples and transitions", (tag, rows, walk)
        if tag == "price":
            # One discount per amount, with cycles across roles. Centre and
            # last tax indices coincide so the initial sparse plan is eligible.
            linked = tuple((i, (i + 1) % 3, c) for i in range(3) for c in range(3))
            linked += ((1, 2, 2), (0, 1, 2))
            yield tag, "linked prices", (tag, linked, (states[-1],) + walk)
            conflict = linked + ((1, 0, 2),)
            yield tag, "late discount conflict", (tag, conflict, (states[3],) + walk)

        # The same repeated index just below and above the support cutoff.
        for width in (6, 7, 127):
            f = (choices[0],) * width
            changed = (choices[1],) + f[1:]
            used = changed[:-1] + (choices[2],)
            yield tag, f"single reader width {width}", (
                tag, ((width - 1,) * 3,), (f, changed, used, used, f))

        # Constant first pair, then the same example with a late exception.
        template = ((0, 1, 2), (1, 0, 3), (0, 0, 2), (0, 1, 4))
        frames = tuple((choices[0], choices[1], choices[t % 3],
                        choices[(t + 1) % 3], choices[(t + 2) % 3]) for t in range(8))
        yield tag, "fixed pair", (tag, template, frames)
        final = (choices[2],) + frames[-1][1:]
        yield tag, "late prefix change", (tag, template, frames[:-1] + (final,))

    yield "price", "large cents", (
        "price", ((0, 1, 2), (0, 1, 1), (0, 1, 2)),
        tuple((10**40 + n, d, t) for n in (1, 3, 9999) for d, t in
              ((5000, 5000), (9999, 0), (10000, 10000), (0, 1))))
    yield "openings", "isolated bits", (
        "openings", ((0, 1, 2), (2, 2, 2)),
        tuple(((1 << 48) - 1, 3 << 46, 1 << i) for i in range(48)))


def publication(q, revisions, live):
    """Stable translations and three rotating promotions, optionally displayed."""
    n = 4 * q
    rotating = (q, 2 * q, n - 1)
    stable = [i for i in range(n) if i not in rotating]
    locales = stable[:q - 1]
    sections = stable[q - 1:2 * q - 2]
    topics = stable[2 * q - 2:]
    rows = tuple(product(locales, sections, topics))
    if live:
        rows += tuple((locales[j], slot, topics[j]) for j, slot in enumerate(rotating))
    state = [""] * n
    for group, prefix in ((locales, "l"), (sections, "section"), (topics, "page")):
        for j, slot in enumerate(group):
            state[slot] = f"{prefix}-{j}"
    frames = []
    for t in range(revisions):
        for j, slot in enumerate(rotating):
            state[slot] = f"notice-{j}-{t}"
        frames.append(tuple(state))
    return "path", rows, tuple(frames)


def rotate(job, shift):
    tag, rows, frames = job
    n = len(frames[0])
    remapped = tuple(tuple((j + shift) % n for j in row) for row in rows)
    return tag, remapped, tuple(f[-shift:] + f[:-shift] for f in frames)


def guarded(job):
    """Isolated alternative refill decision for paths, with work accounting."""
    tag, rows, frames = job
    users = [[] for _ in frames[0]]
    for i, triple in enumerate(rows):
        for j in triple:
            users[j].append(i)
    old = frames[0]
    values = [evaluate(tag, old[a], old[b], old[c]) for a, b, c in rows]
    output = [tuple(values)]
    writes = len(rows)
    checks = 0
    for state in frames[1:]:
        pending = []
        for j, (a, b) in enumerate(zip(old, state)):
            checks += 1
            if a != b:
                if len(pending) + len(users[j]) >= len(rows):
                    pending = range(len(rows))
                    break
                pending.extend(users[j])
        for i in pending:
            a, b, c = rows[i]
            values[i] = evaluate(tag, state[a], state[b], state[c])
        writes += len(pending)
        output.append(tuple(values) if pending else output[-1])
        old = state
    return tuple(output), writes, checks


def retention(answer):
    # Consecutive positions only. Identity is an observation, never a requirement.
    strings = len(answer[0])
    tuples = 1
    for old, new in zip(answer, answer[1:]):
        strings += sum(a is not b for a, b in zip(old, new))
        tuples += int(old is not new)
    return strings, tuples


def main(original_path, improved_path):
    direct = load("trial", original_path).direct
    improved = load("candidate", improved_path).improved
    saved = []
    totals = {"openings": 0, "price": 0, "path": 0}
    positions = 0
    guard_checks = 0

    def check(label, job, invariant=None):
        nonlocal positions, guard_checks
        tag, rows, frames = job
        expected = oracle(job)
        if invariant is not None:
            verify((label, "rotation"), expected, invariant)
        totals[tag] += 1
        positions += len(rows) * len(frames)
        for fn in (direct, improved):
            reply = fn(job)
            name = (label, fn.__name__)
            verify(name, reply, expected)
            saved.append((name, reply, expected))
        if tag == "path" and frames and rows:
            alternative, writes, checks = guarded(job)
            verify((label, "guard"), alternative, expected)
            saved.append(((label, "guard"), alternative, expected))
            guard_checks += 1
            return expected, reply, writes, checks

    for tag, label, job in small_jobs():
        check((tag, label), job)
    for live in (True, False):
        for q, revisions, shifts in ((4, 7, range(16)), (8, 33, (0, 1))):
            base = publication(q, revisions, live)
            invariant = oracle(base)
            observed = []
            for shift in shifts:
                job = rotate(base, shift)
                _, reply, writes, checks = check((live, q, shift), job, invariant)
                actual = retention(reply)
                observed.append(actual)
                if q == 8:
                    print(f"live={live} shift={shift} rows={len(job[1])} frames={revisions} "
                          f"candidate_strings={actual[0]} candidate_tuples={actual[1]} "
                          f"guard_writes={writes} guard_slot_checks={checks}")
            if q == 4:
                print(f"live={live} rotations={len(observed)} retention_counts="
                      f"{[(pair, observed.count(pair)) for pair in sorted(set(observed))]}")
    for label, reply, expected in saved:
        verify((label, "saved"), reply, expected)
    print("PASS", totals, "row positions per method", positions,
          "guard checks", guard_checks, "saved replies", len(saved))


if __name__ == "__main__":
    if len(argv) != 3:
        raise SystemExit("usage: audit.py trial.py improved.py")
    main(argv[1], argv[2])
