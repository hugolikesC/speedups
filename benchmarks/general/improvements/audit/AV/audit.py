"""Compare two reviewed modules with independent prefix simulations."""

import importlib.util
import sys
from itertools import product


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ValueError(name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def press(jobs):
    # Schedule the first machine completely before scheduling the second.
    ready = []
    clock = 0
    for release, duration, binding in jobs:
        if clock < release:
            clock = release
        clock += duration
        ready.append((clock, binding))
    finish = 0
    for arrival, duration in ready:
        if finish < arrival:
            finish = arrival
        finish += duration
    return clock, finish


def wrap(widths):
    lines = [""]
    for w in widths:
        word = "x" * w
        attempt = " ".join((lines[-1], word)) if lines[-1] else word
        if not w or len(attempt) > 40:
            lines.append(word)
        else:
            lines[-1] = attempt
    return len(lines) - 1, len(lines[-1])


def paint(dabs, background=(255, 255, 255)):
    # Round by comparing the remainder with a half, separately per channel.
    out = []
    for lane, intensity in enumerate(background):
        for dab in dabs:
            alpha = dab[3]
            numerator = intensity * (255 - alpha) + dab[lane] * alpha
            whole, remainder = divmod(numerator, 255)
            intensity = whole + (2 * remainder > 255)
        out.append(intensity)
    return tuple(out)


def reference(payload):
    tag, initial, events = payload
    fold = {"press": press, "wrap": wrap, "blend": paint}[tag]
    current = list(initial)
    replies = []
    for event in events:
        if type(event) is int:
            replies.append(fold(current[:event]))
        else:
            i, value = event
            current[i] = value
    return tuple(replies)


def tail_probe(payload):
    """One cached two-dab certificate, with ordinary recomputation on failure."""
    _, initial, events = payload
    current = list(initial)
    prior = fixed = None
    hits = tests = fallback_steps = 0
    replies = []
    for event in events:
        if type(event) is not int:
            i, value = event
            current[i] = value
            continue
        if event >= 2:
            tail = (current[event - 2], current[event - 1])
            if prior != tail:
                tests += 1
                low = paint(tail, (0, 0, 0))
                high = paint(tail)
                fixed = low if low == high else None
                prior = tail
            elif fixed is not None:
                hits += 1
            if fixed is not None:
                replies.append(fixed)
                continue
        fallback_steps += event
        replies.append(paint(current[:event]))
    return tuple(replies), (tests, hits, fallback_steps)


def small_cases():
    alphabets = {
        "wrap": (0, 1, 19, 40),
        "press": ((0, 1, 3), (0, 4, 1), (7, 1, 1), (13, 2, 8)),
        "blend": ((0, 0, 0, 255), (255, 2, 1, 0),
                  (0, 1, 255, 127), (128, 0, 1, 254)),
    }
    for tag, alphabet in alphabets.items():
        for length in range(4):
            for data in product(alphabet, repeat=length):
                events = list(range(length + 1))
                for i in range(length):
                    for new in alphabet:
                        events.extend(((i, new), (i, new), i, i + 1, length))
                        events.extend(((i, data[i]), length))
                yield "small", (tag, data, tuple(events))


def boundaries():
    # A persistent shift forces promotion. Exercise clipped and full leaves,
    # interior reads, writes on either side of a leaf and late cancellation.
    for n in (17, 23, 24, 25, 31, 32, 33, 63, 64, 65):
        for tag, initial, first, replacement in (
            ("press", (0, 7, 2), (0, 8, 2), (3, 5, 2**80)),
            ("wrap", 1, 40, 0),
            ("blend", (0, 0, 0, 0), (7, 4, 11, 255), (13, 2, 17, 128)),
        ):
            events = [n, (0, first), n]
            for i in (1, 7, 8, 15, 16, n - 2, n - 1):
                events.extend(((i, replacement), (n - 1, first), i, i + 1, n,
                               (i, initial), (n - 1, initial), n - 1, n))
            events.extend(range(n, -1, -1))
            yield "boundary", (tag, (initial,) * n, tuple(events))

    yield "inside", ("wrap", (1, 19, 20, 0) * 20,
                     (80, (65, 40)) + (40,) * 131 + (66, 79, 80))
    jobs = ((0, 4, 3),) * 51
    yield "ordered-edit", ("press", jobs,
                           (51, (0, (0, 9, 4)), 51, (8, (0, 0.1, 0.05)), 13, 51))
    yield "unread-time", ("press", jobs + ((0, 0.1, 0.05),),
                          (45, (0, (0, 9, 4)), 40, 52))
    weak = (0, 0, 0, 243)
    strong = (0, 0, 0, 244)
    dark, light = (0, 0, 0, 255), (255, 255, 255, 255)
    yield "rounding", ("blend", (dark, weak, weak),
                       (3, (0, light), 3, (1, strong), (2, strong), 3,
                        (0, dark), 3, 1, 0, (1, weak), (2, weak), (0, light), 3))
    yield "lanes", ("blend", (dark,) + ((0, 0, 0, 0),) * 42,
                    (43, (0, light), 43, (0, (1, 255, 255, 255)), 43,
                     (8, (0, 120, 0, 73)), 9, 43, (8, (0, 120, 17, 73)), 43))


def hidden_layers():
    # A tint preview with an adjustable base, pairs of very light corrections
    # and two successive high-coverage coats.
    pair = ((255, 255, 255, 1), (0, 0, 0, 2))
    coat = (23, 201, 121, 245)
    for c in range(63, 128):
        base = (c,) * 3
        assert paint(pair[:1], base) == (c + 1,) * 3
        assert paint(pair, base) == base
    for c in range(256):
        assert paint((coat, coat), (c,) * 3) == coat[:3]

    data = ((63, 63, 63, 255), (0, 0, 0, 0)) + pair * 126 + (coat, coat)
    events = [len(data)]
    for c in range(64, 128):
        events.extend(((0, (c, c, c, 255)), len(data)))
    return "blend", data, tuple(events)


def exact(want, got, where):
    if type(want) is not type(got):
        raise AssertionError((where, type(want), type(got)))
    if type(want) is tuple:
        if len(want) != len(got):
            raise AssertionError((where, len(want), len(got)))
        for i, (a, b) in enumerate(zip(want, got)):
            exact(a, b, where + (i,))
    elif want != got:
        raise AssertionError((where, want, got))


def main():
    if len(sys.argv) != 3:
        raise SystemExit("Expected the reviewed trial.py and improved.py paths")
    direct = load("original", sys.argv[1]).direct
    improved = load("candidate", sys.argv[2]).improved
    cases = [*small_cases(), *boundaries(), ("layers", hidden_layers())]
    saved = []
    counts = {}
    probe_checks = 0
    for index, (label, payload) in enumerate(cases):
        expected = reference(payload)
        totals = counts.setdefault(payload[0], [0, 0])
        totals[0] += 1
        totals[1] += len(expected)
        for name, method in (("direct", direct), ("improved", improved)):
            result = method(payload)
            location = (index, label, payload[0], name)
            exact(expected, result, location)
            saved.append((expected, result, location))
        if payload[0] == "blend":
            result, stats = tail_probe(payload)
            exact(expected, result, (index, label, "probe"))
            probe_checks += 1
            if label == "layers":
                assert stats == (1, 64, 0)
                assert expected == ((23, 201, 121),) * 65
                print("layers tests, hits, fallback steps", stats)
    for expected, result, location in saved:
        exact(expected, result, ("retained",) + location)
    for tag, (jobs, reads) in counts.items():
        print(tag, "jobs", jobs, "reads", reads)
    print("PASS jobs", len(cases), "reads per method", sum(c[1] for c in counts.values()),
          "retained batches", len(saved), "probe jobs", probe_checks)


if __name__ == "__main__":
    main()
