"""Compare full answers, including immutable frames retained across jobs."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import permutations, product
from sys import argv

from improved import improved, _box, _covers, _tiles


def _load(name, source):
    spec = spec_from_file_location(name, source)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _verify(payload, reply):
    assert type(reply) is tuple and len(reply) == 1 + len(payload[3])
    for frame in reply:
        assert type(frame) is bytes and len(frame) == len(payload[1])
        assert set(frame) <= {0, 1}


def _compare(name, payload, methods):
    answers = []
    for method in methods:
        result = method(payload)
        _verify(payload, result)
        if answers and result != answers[0]:
            for j, (expected, actual) in enumerate(zip(answers[0], result)):
                if expected != actual:
                    raise AssertionError((name, method.__name__, j, expected, actual))
        answers.append(result)
    return answers


def _frames(answers):
    # Count identity changes in the returned objects, not internal allocations.
    return [1 + sum(a is not b for a, b in zip(reply, reply[1:]))
            for reply in answers]


def _frontiers(payload, direct):
    """Reconstruct final-stage input sizes independently on rotating runs."""
    kind, rows, initial, edits = payload
    if kind == "delivery":
        box = _box(rows)
        if 2 * sum(_covers(box, rule) for rule in initial) >= len(initial):
            return
    rules = list(initial)
    current = None
    total = built = gathered = screened = shortcuts = 0
    summary = None
    for k, value in edits:
        old = rules[k]
        if old == value:
            continue
        if k != current:
            if kind == "machines":
                others = rules.copy()
                others[k] = 0
            else:
                others = rules[:k] + rules[k+1:]
            frame, = direct((kind, rows, tuple(others), ()))
            active = [r for r, flag in zip(rows, frame) if flag]
            summary = None
            current = k
        elif len(active) > 1:
            if summary is None:
                built += 1
                gathered += len(active)
                if kind == "machines":
                    summary = 0
                    for row in active:
                        summary |= row[k]
                elif kind == "exclude":
                    summary = b"".join(active)
                else:
                    summary = _box(active)
            if kind == "machines":
                done = (value & summary) in (0, old & summary)
            elif kind == "exclude":
                done = value not in summary
            else:
                done = _covers(summary, value)
            if done:
                screened += len(active)
                shortcuts += 1
        total += len(active)
        rules[k] = value
    print("  summaries", built, "over", gathered, "row visits |",
          shortcuts, "whole-set decisions for", screened, "of", total,
          "final-stage row tests")


def _geometry(payload):
    """Derive work on the common dense path, stopping at a sparse conversion."""
    kind, rows, initial, edits = payload
    if kind != "delivery" or not rows or not initial:
        return
    box = _box(rows)
    if 2 * sum(_covers(box, c) for c in initial) < len(initial):
        return
    tiles = _tiles(rows, box)
    rules = [None] * len(initial)
    counts = [0] * len(initial)
    full_tests = partials = tile_tests = point_tests = list_updates = 0
    for k, circle in (*enumerate(initial), *edits):
        if rules[k] == circle:
            # The rival does not eliminate an identical replacement here.
            return
        rules[k] = circle
        full_tests += 1
        before = counts[k]
        counts[k] = 0
        if not _covers(box, circle):
            partials += 1
            for bounds, points in tiles:
                tile_tests += 1
                if not _covers(bounds, circle):
                    point_tests += len(points)
                    a, b, rr = circle
                    counts[k] += sum((x-a)**2 + (y-b)**2 > rr for _, x, y in points)
        list_updates += before + counts[k]
        if sum(counts) > len(rows):
            return
    print("  dense, whole-box tests per method", full_tests,
          "rival point tests", partials * len(rows),
          "group assignments", len(rows) if partials else 0,
          "tile tests", tile_tests, "remaining point tests", point_tests,
          "exception increments and decrements", list_updates)


def _edges():
    yield "empty", ("exclude", (), (), ())
    yield "no conditions", ("machines", ((), (), ()), (), ())
    yield "empty rows", ("delivery", (), ((0, 0, 1),), ((0, (1, -1, 0)),))
    yield "no edits", ("exclude", (b"", b"x", b"xx"), (b"", b"x"), ())
    yield "second failure", (
        "exclude", (b"red", b"red blue", b"green", b"red blue"), (b"red", b"gray"),
        ((1, b"blue"), (0, b"gold"), (0, b""), (1, b"blue"), (0, b"red")))
    yield "overlapping values", (
        "exclude", (b"", b"\x00", b"\x00a\xff", b"\xff", b"abc", b"ab"),
        (b"b", b"b", b"cd"),
        ((1, b"z"), (0, b"z"), (0, b"\x00a"), (2, b"\xff"),
         (0, b"abc"), (2, b""), (2, b"\xff\x00"), (0, b"\x00")))
    # Every three-line layout, including repeated zero-length boundaries.
    probes = (b"y", b"ab", b"ba", b"aaa", b"aa", b"", b"a", b"b", b"abab", b"x")
    for lines in product((b"", b"a", b"b", b"aa", b"ab"), repeat=3):
        yield "packed boundaries", ("exclude", lines, (b"x",), tuple((0, p) for p in probes))
    repeated = (b"", b"a", b"", b"aba", b"ba", b"ab", b"", b"") * 5
    yield "overlaps after boundary hits", (
        "exclude", repeated, (b"x",), tuple((0, p) for p in probes))

    profiles = tuple(product((0, 1), repeat=3))
    for initial in profiles:
        for order in permutations(range(3)):
            edits = tuple((j, v) for j in (*order, *order[::-1], *order)
                          for v in (1 - initial[j], 0, initial[j]))
            yield "rule motion", ("machines", profiles, initial, edits)

    big = 1 << 180
    yield "wide masks", (
        "machines", ((big, 1), (big, 1), (big + 1, 2), (0, big)), (0, big),
        ((0, big), (0, 2*big), (0, 4*big), (0, 1), (1, 1), (1, 2), (0, 0)))
    yield "exact circles", (
        "delivery", ((big, 0), (big + 3, 4), (big + 3, 4), (big - 4, -3)),
        ((big, 0, 25), (big, 0, 24), (0, 0, 0)),
        ((2, (big, 0, 25)), (1, (big, 0, 25)), (1, (big, 0, 26)),
         (1, (big, 0, 24)), (0, (big, 0, 0)), (1, (big, 0, 0))))
    yield "degenerate tiles", (
        "delivery", tuple((0, y) for y in range(-4, 5)),
        ((0, 0, 16), (0, 1, 25)), ((0, (0, 0, 15)), (1, (0, 0, 15)),
                                     (0, (0, 0, 16)), (1, (0, 0, 16))))
    grid = tuple(product(range(-4, 5), repeat=2))
    wide, narrow = (0, 0, 32), (0, 0, 0)
    edits = ((0, narrow), (1, narrow), (2, narrow), (0, wide), (2, wide),
             (1, wide), (3, (4, 4, 64)), (3, (4, 4, 65)))
    yield "dense then sparse", ("delivery", grid, (wide,) * 4, edits)
    yield "initial conversion", ("delivery", grid, (narrow, narrow, wide, wide), edits)

    # Large stable candidate set, many positives in every packed search.
    busy = tuple(b"alphabet gamma beta alphabet" for _ in range(128))
    yield "frequent hits", ("exclude", busy, (b"absent",),
                            tuple((0, w) for w in (b"alpha", b"beta", b"gamma") * 10))
    # Many stages with no released rows. Changing one rule never frees a row.
    yield "hidden changes", (
        "exclude", (b"keep",) * 64, (b"keep",) + (b"off",) * 127,
        tuple((j, b"on") for j in range(1, 128)))
    yield "irrelevant mask bits", (
        "machines", tuple((1 << (j % 6),) for j in range(128)), (0,),
        tuple((0, 1 << j) for j in range(6, 38)))


def main():
    if len(argv) != 3:
        raise SystemExit("expected trial.py and competitor.py as arguments")
    trial = _load("original", argv[1])
    rival = _load("rival", argv[2])
    methods = (trial.direct, trial.strong, trial.optimized, rival.competitor, improved)
    print("First frame plus changes of frame identity in method order")
    print(*(f.__name__ for f in methods))
    retained = []
    for seed in (1, 2):
        for name, payload in trial.cases(seed).items():
            results = _compare((seed, name), payload, methods)
            retained.append((payload, results))
            print(seed, name, _frames(results))
            _frontiers(payload, trial.direct)
            _geometry(payload)
    count = 0
    for name, payload in _edges():
        answers = _compare(name, payload, methods)
        if name in ("hidden changes", "frequent hits", "irrelevant mask bits"):
            print(name, _frames(answers))
        count += 1
    for payload, results in retained:
        assert all(answer == results[0] for answer in results)
        assert improved(payload) == results[0]
    print("ok", len(retained), "generated jobs and", count, "extra jobs")


if __name__ == "__main__":
    main()
