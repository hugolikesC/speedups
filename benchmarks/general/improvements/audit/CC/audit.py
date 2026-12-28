"""Full-reply checks for two previously inspected Boolean replay modules."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(payload):
    kind, spec, initial, edits = payload
    flags = list(initial)
    if kind == "audio":
        signals, patch = spec
        size = len(signals)

        def observe(watch):
            # Follow one channel back through enabled swaps.
            for a, b, key in reversed(patch):
                if flags[key]:
                    if watch == a:
                        watch = b
                    elif watch == b:
                        watch = a
            return signals[watch]

    elif kind == "rail":
        size = len(spec) + 1

        def observe(watch):
            pending = [watch]
            seen = set()
            while pending:
                stop = pending.pop()
                if stop == 0:
                    return 1
                if stop not in seen:
                    seen.add(stop)
                    pending.extend(src for src, key in spec[stop - 1] if flags[key])
            return 0

    else:
        base = len(flags)
        size = base + len(spec)

        def observe(watch):
            if watch < base:
                return flags[watch]
            a, b, c, d = spec[watch - base]
            return max(min(observe(a), observe(b)), min(observe(c), observe(d)))

    replies = []
    for key, value, watch in edits:
        old = flags[key]
        flags[key] = value
        replies.append((old, observe(watch)))
    return tuple(replies), tuple(flags), tuple(observe(i) for i in range(size))


def projected_audio(payload):
    """Keep every receipt, rerouting only when an input to the patch changes."""
    _, (signals, patch), initial, edits = payload
    used = {key for _, _, key in patch}
    flags = list(initial)
    replies = []
    passes = 0

    def route():
        nonlocal passes
        passes += 1
        out = list(signals)
        for a, b, key in patch:
            if flags[key]:
                out[a], out[b] = out[b], out[a]
        return tuple(out)

    out = route()
    for key, value, watch in edits:
        old = flags[key]
        flags[key] = value
        if old != value and key in used:
            out = route()
        replies.append((old, out[watch]))
    return (tuple(replies), tuple(flags), out), passes * len(patch)


def verify(actual, expected, where):
    if type(actual) is not type(expected):
        raise AssertionError((where, type(actual), type(expected)))
    if type(expected) is tuple:
        if len(actual) != len(expected):
            raise AssertionError((where, len(actual), len(expected)))
        for i, (x, y) in enumerate(zip(actual, expected)):
            verify(x, y, (where, i))
    elif actual != expected:
        raise AssertionError((where, actual, expected))


def circuits():
    return (
        ("rail", (((0, 0),), ((0, 1), (1, 0)), ((1, 1), (2, 0))), 4),
        ("kits", ((0, 0, 1, 1), (2, 1, 0, 1)), 4),
        ("audio", ((1, 0, 0), ((0, 1, 0), (1, 2, 1), (0, 2, 0))), 3),
    )


def pad_controls(payload, n):
    # In kits every assembly number moves when raw parts are inserted.
    kind, spec, initial, edits = payload
    extra = tuple(i % 2 for i in range(n - 2))
    if kind == "kits":
        def moved(i):
            return i if i < 2 else i + len(extra)
        spec = tuple(tuple(moved(i) for i in recipe) for recipe in spec)
        edits = tuple((key, bit, moved(watch)) for key, bit, watch in edits)
    return kind, spec, initial + extra, edits


def sparse_bus(n):
    # Every control changes. Three of them route the signal to the next output.
    middle = n // 2
    initial = tuple(i % 2 for i in range(n))
    patch = ((0, 1, 0), (1, 2, middle), (2, 3, n - 1))
    arrivals = {0: 1, middle: 2, n - 1: 3}
    edits = tuple((i, 1 - old, arrivals.get(i, i % 4)) for i, old in enumerate(initial))
    return "audio", ((1, 0, 0, 0), patch), initial, edits


def main(trial_path, improved_path):
    direct = load("original_replay", trial_path).direct
    improved = load("bounded_replay", improved_path).improved
    saved = []
    edit_count = 0

    def run(payload):
        nonlocal edit_count
        edit_count += len(payload[3])
        expected = reference(payload)
        results = [("direct", direct(payload)), ("improved", improved(payload))]
        tests = None
        if payload[0] == "audio":
            projected, tests = projected_audio(payload)
            results.append(("projected", projected))
        for method, result in results:
            verify(result, expected, (len(saved), payload[0], method))
        saved.append((expected, results))
        return results[1][1], tests

    for kind, spec in (("rail", ()), ("kits", ()), ("audio", ((1, 0), ()))):
        run((kind, spec, (), ()))

    for kind, spec, size in circuits():
        alphabet = tuple(product(range(2), range(2), range(size)))
        for initial in product(range(2), repeat=2):
            for length in range(3):
                for edits in product(alphabet, repeat=length):
                    run((kind, spec, initial, edits))
    print("empty and exhaustive jobs", len(saved))

    # The same history under three different choices of replay strategy.
    for kind, spec, size in circuits():
        edits = tuple((i % 2, (i // 4) % 2, (i + i // 5) % size)
                      for i in range(4097))
        for length in (512, 513, 4096, 4097):
            payload = kind, spec, (1, 0), edits[:length]
            baseline, _ = run(payload)
            for width in (13, 1025):
                larger = pad_controls(payload, width)
                (replies, flags, outputs), _ = run(larger)
                if kind == "kits":
                    outputs = outputs[:2] + outputs[width:]
                verify((replies, flags[:2], outputs), baseline, (kind, width, length))
                verify(flags[2:], larger[2][2:], "untouched controls")

    print("bank edits blocks control_pass_visits direct_switch_tests projected_switch_tests")
    for n in (1025, 4097, 8193):
        payload = sparse_bus(n)
        (replies, flags, outputs), tests = run(payload)
        assert outputs == (0, 0, 0, 1) and tests == 12
        assert all(replies[j] == (0, 1) for j in (0, n // 2, n - 1))
        assert flags == tuple(1 - x for x in payload[2])
        # The reviewed binary path builds, masks and extracts every column.
        blocks = (n + 511) // 512
        print(n, len(replies), blocks, 3 * n * blocks, 3 * n, tests)

    for job, (expected, results) in enumerate(saved):
        for method, result in results:
            verify(result, expected, ("retained", job, method))
    print("PASS", len(saved), "jobs", edit_count, "edits",
          sum(len(results) for _, results in saved), "saved replies rechecked")


if __name__ == "__main__":
    main(*sys.argv[1:])
