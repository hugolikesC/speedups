"""Exercise byte-script snapshots and a bounded cache of visible outputs."""

from collections import OrderedDict
from functools import lru_cache
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys


def load(name, filename):
    """Load only the two previously reviewed modules supplied as arguments."""
    spec = spec_from_file_location(name, filename)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def scalar(job):
    kind, source, initial, edits = job
    script = list(initial)

    def run(x):
        if kind == "keys":
            for a, b in script:
                if x == a:
                    x = b
                elif x == b:
                    x = a
        elif kind == "stock":
            for change in script:
                x += change
                if x < 0:
                    x = 0
                elif x > 255:
                    x = 255
        elif kind == "layers":
            for test, toggle in script:
                if x & (1 << test):
                    x ^= 1 << toggle
        else:
            raise ValueError(kind)
        return x

    results = [bytes(run(x) for x in source)]
    for index, command in edits:
        script[index] = command
        results.append(bytes(run(x) for x in source))
    return tuple(results)


def projected(evaluate, job):
    """Render one representative per source symbol, then expand on a miss."""
    kind, source, script, edits = job
    alphabet = bytes(dict.fromkeys(source))
    signatures = evaluate((kind, alphabet, script, edits))

    @lru_cache(maxsize=64)
    def expand(signature):
        return source.translate(bytes.maketrans(alphabet, signature))

    answers = tuple(map(expand, signatures))
    misses = expand.cache_info().misses
    expand.cache_clear()
    return answers, misses


def compare(tag, expected, answers):
    if type(answers) is not tuple or len(answers) != len(expected):
        raise AssertionError((tag, "reply type or length", type(answers)))
    for version, (want, got) in enumerate(zip(expected, answers)):
        if type(got) is not bytes or got != want:
            raise AssertionError((tag, version, type(got), want, got))


def small_scripts():
    choices = {
        "keys": (b"\x00\x00", b"\x00\x01", b"\x01\x02"),
        "stock": (-255, -1, 1, 255),
        "layers": ((0, 0), (0, 1), (1, 0), (1, 1)),
    }
    samples = bytes((0, 1, 2, 3, 127, 128, 254, 255))
    for kind, commands in choices.items():
        edits = tuple(product(range(2), commands))
        for initial in product(commands, repeat=2):
            for changes in product(edits, repeat=2):
                yield kind, samples, initial, changes


def boundaries():
    all_bytes = bytes(range(256))
    choices = {
        "keys": tuple(bytes((i, (i + 1) % 256)) for i in range(256)),
        "stock": tuple(range(-255, 256)),
        "layers": tuple(product(range(8), repeat=2)),
    }
    for kind, commands in choices.items():
        initial = (commands[0],)
        changes = tuple((0, cmd) for cmd in commands[1:])
        yield kind, all_bytes, (), ()
        yield kind, b"", initial, changes[:3]
        yield kind, all_bytes, commands[:7], ()
        yield kind, all_bytes, initial, changes
    # Commands hidden by a constant suffix will matter again when it changes.
    yield "stock", all_bytes + b"\xff", (1, -1, 255, -3), (
        (0, -250), (1, 20), (2, 0), (1, 255), (0, 250), (1, -240),
        (3, -255), (2, 255), (0, -255), (3, 0), (2, -1))
    yield "keys", b"\x00\x01\x02", (b"\x00\x01",), (
        (0, b"\x01\x00"), (0, b"\x02\x02"), (0, b"\x00\x00"))


def scattered():
    # Force long cursor moves, then split non-power-of-two intervals in
    # scrambled order and revisit all heads in the opposite order.
    n = 37
    order = tuple((17 * i) % n for i in range(n))
    sites = (0, 18, 36) * 3 + order + order[::-1]
    commands = {
        "keys": (b"\xfe\xfe", b"\x00\x01", b"\x01\x02", b"\x02\x00"),
        "stock": (0, 1, -1, 2),
        "layers": ((7, 7), (2, 3), (3, 3), (3, 2)),
    }
    for kind, pool in commands.items():
        initial = (pool[0],) * n
        visits = [0] * n
        changes = []
        for i in sites:
            visits[i] += 1
            changes.append((i, pool[1 + (visits[i] - 1) % 3]))
        changes.append(changes[-1])
        for extra in (b"", b"\xff"):
            yield kind, bytes(range(256)) + extra, initial, tuple(changes)


def remap(period, dense):
    # The first swap is visible. The next swap cycles over different pairs.
    # Finally make a previously hidden code reachable from input zero.
    source = bytes(range(256)) * 8 if dense else b"\x00\x01" * 1024
    initial = b"\x00\x01", b"\x02\x03"
    edits = tuple((1, bytes((2, 3 + i % period))) for i in range(1, 2 * period))
    return "keys", source, initial, edits + ((0, b"\x00\x02"),)


def miss_count(keys):
    cache = OrderedDict()
    misses = 0
    for key in keys:
        if key in cache:
            cache.move_to_end(key)
        else:
            misses += 1
            cache[key] = None
            if len(cache) > 64:
                cache.popitem(last=False)
    return misses


def object_count(outputs):
    # Object sharing is an observation, never an answer requirement.
    representatives = []
    for result in outputs:
        if all(result is not other for other in representatives):
            representatives.append(result)
    return len(representatives)


def main():
    if len(sys.argv) != 3:
        raise SystemExit("expected trial.py and improved.py")
    original = load("original", sys.argv[1])
    candidate = load("candidate", sys.argv[2])
    saved = []

    def exercise(tag, job):
        reference = scalar(job)
        direct = original.direct(job)
        improved = candidate.improved(job)
        compare((tag, "direct"), reference, direct)
        compare((tag, "improved"), reference, improved)
        compact, misses = projected(candidate.improved, job)
        compare((tag, "projected"), reference, compact)
        saved.append((tag, reference, direct, improved, compact))
        return improved, compact, misses

    for group in (small_scripts, boundaries, scattered):
        jobs = versions = 0
        for job in group():
            exercise((group.__name__, jobs, job[0]), job)
            jobs += 1
            versions += len(job[3]) + 1
        print(group.__name__, jobs, "jobs", versions, "versions")

    for period, dense in ((64, False), (65, False), (65, True)):
        tag = "remap", period, dense
        job = remap(period, dense)
        outputs, compact, misses = exercise(tag, job)
        kind, source, initial, edits = job
        tables = scalar((kind, bytes(range(256)), initial, edits))
        full = miss_count(tables)
        expected = period + 1 if period == 64 else 2 * period + 1
        if full != expected or misses != (full if dense else 2):
            raise AssertionError((tag, full, misses))
        if outputs[-1][0] != period + 2:
            raise AssertionError((tag, "hidden swap lost"))
        print(tag, "symbols", len(set(source)), "versions", len(outputs),
              "distinct answers", len(set(outputs)), "full table misses", full,
              "projected misses", misses, "retained byte objects",
              object_count(outputs), object_count(compact))

    for tag, expected, direct, improved, compact in saved:
        for method, output in (("direct", direct), ("improved", improved),
                               ("projected", compact)):
            compare((tag, method, "retained"), expected, output)
    print("PASS", len(saved), "jobs", sum(len(row[1]) for row in saved),
          "versions per evaluator", 3 * len(saved), "retained tuples")


if __name__ == "__main__":
    main()
