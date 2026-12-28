"""Audit ordered replay at false anchors, state boundaries and dense closures."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys


def load_reviewed(name, path):
    # Both sources must be inspected before supplying them to this checker.
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(payload):
    kind, state, data = payload
    events = bytearray()
    amount = 0
    if kind == "relay":
        level, active = state
        for bit in data:
            old = level
            level = min(5, max(0, old + 2 * bit - 1))
            if old != level and level in (0, 5):
                target = level == 5
                if active != target:
                    events.extend(b"+" if target else b"-")
                active = target
            amount += int(active)
        state = level, active
    elif kind == "pack":
        remaining = 32 - state
        for item in data:
            if item > remaining:
                events.append(32 - remaining)
                amount += remaining
                remaining = 32
            remaining -= item
        state = 32 - remaining
    elif kind == "raster":
        brightness = state
        for shade in data:
            brightness += shade
            printed = brightness // 256
            events.append(printed - amount)
            amount = printed
        state = brightness % 256
    else:
        raise ValueError(kind)
    return state, amount, bytes(events)


def same(actual, expected):
    if type(actual) is not type(expected):
        return False
    if type(expected) is tuple:
        return len(actual) == len(expected) and all(
            same(x, y) for x, y in zip(actual, expected))
    return actual == expected


def combine(first, second):
    return second[0], first[1] + second[1], first[2] + second[2]


def retry_one_run(payload, direct):
    """Try the next occurrence after a false anchor. Replay one fixed point."""
    kind, initial, data = payload
    n = len(data)
    searches = checked = 0
    for i in range(0, n - 127, 192):
        anchor = data[i:i + 64]
        start = i + 1
        for _ in range(2):
            searches += 1
            j = data.find(anchor, start, i + 64 + 1024)
            if j < 0:
                break
            word = data[i:j]
            if not data.startswith(word, j):
                start = j + 1
                continue
            head = direct((kind, initial, data[:i]))
            once = direct((kind, head[0], word))
            if not same(once[0], head[0]):
                # No cycle proof. Process everything after the first word.
                suffix = direct((kind, once[0], data[j:]))
                return combine(combine(head, once), suffix), n, searches, checked
            p = len(word)
            end = j + p
            while data.startswith(word, end):
                end += p
            checked = end - j
            copies = (end - i) // p
            middle = once[0], once[1] * copies, once[2] * copies
            tail = direct((kind, once[0], data[end:]))
            return combine(combine(head, middle), tail), n - checked, searches, checked
    return direct(payload), n, searches, checked


def single_item_cartons(used, data):
    """Special case for all items strictly larger than half a carton."""
    if not data or min(data) <= 16:
        return None
    first = used + data[0]
    if first > 32:
        fills = bytes((used,)) + data[:-1]
    elif len(data) == 1:
        return first, 0, b""
    else:
        fills = bytes((first,)) + data[1:-1]
    return data[-1], len(fills) * 32 - sum(fills), fills


def small():
    for used in range(33):
        yield "pack", used, b""
        for size in (1, 2, 3):
            for digits in product((1, 16, 17, 32), repeat=size):
                word = bytes(digits)
                yield "pack", used, word * (128 // size + 1) + word[:used % size]
        for digits in ((17,), (32,), (17, 32, 18), (16, 17)):
            yield "pack", used, bytes(digits)

    for level, active in product(range(6), (False, True)):
        yield "relay", (level, active), b""
        for digits in product((0, 1), repeat=7):
            word = bytes(digits)
            yield "relay", (level, active), word * 19 + word[:3]

    for carry in range(256):
        yield "raster", carry, b""
        for shade in (0, 1, 128, 255):
            yield "raster", carry, bytes((shade,)) * 257


def irregular_pixels():
    # Only the first byte of each eight-byte record equals 255.
    return b"".join(bytes((255, 254 - i % 24, 254 - (i // 24) % 24,
                           254 - i // 576, 254, 254, 254, 254))
                    for i in range(8192))


def heavy_items():
    # Unique base-15 counters between markers rule out close anchor matches.
    return b"".join(bytes((32, 17 + i % 15, 17 + (i // 15) % 15,
                           17 + i // 225, 21, 22, 19, 17))
                    for i in range(2048))


def main(original_path, improved_path):
    trial = load_reviewed("original", original_path)
    candidate = load_reviewed("candidate", improved_path)
    saved = []
    totals = {kind: [0, 0] for kind in ("relay", "pack", "raster")}
    guarded = 0

    def compare(tag, actual, expected, payload):
        if not same(actual, expected):
            kind, initial, data = payload
            print("MISMATCH", tag, kind, "initial", initial, "length", len(data))
            print("expected", expected[:2], "actual", actual[:2])
            for index, (x, y) in enumerate(zip(expected[2], actual[2])):
                if x != y:
                    print("first unequal output byte", index, x, y)
                    break
            raise AssertionError((tag, payload))
        saved.append((actual, expected))

    def check(payload, splits=()):
        nonlocal guarded
        kind, initial, data = payload
        expected = reference(payload)
        compare("direct", trial.direct(payload), expected, payload)
        compare("improved", candidate.improved(payload), expected, payload)
        if kind == "pack":
            result = single_item_cartons(initial, data)
            if result is not None:
                compare("half capacity guard", result, expected, payload)
                guarded += 1
        for cut in splits:
            first = candidate.improved((kind, initial, data[:cut]))
            second = candidate.improved((kind, first[0], data[cut:]))
            compare(("split", cut), combine(first, second), expected, payload)
        totals[kind][0] += 1
        totals[kind][1] += len(data)
        return expected

    for payload in small():
        check(payload)

    pixels = irregular_pixels()
    for size in (1, 31, 32, 33, 127, 128, 191, 192, 255, 256, 257,
                 2048, 2049, 65534, 65535, 65536):
        data = pixels[:size]
        assert list(candidate._spans(data)) == [(data, 1)]
        check(("raster", 255, data))

    heavy = heavy_items()
    assert list(candidate._spans(heavy * 2)) == [(heavy, 2)]
    result = check(("pack", 0, heavy * 2), (16383, 16384, 16385))
    assert result[2] == (heavy * 2)[:-1]
    p = len(heavy)
    print("heavy input", 2 * p, "closed", len(result[2]), "derived bisections", p + 1,
          "comparison lower bound", (p + 1) * (p.bit_length() - 1))

    for kind, initial, a, b in (("relay", (0, False), 0, 1),
                                ("pack", 0, 1, 32), ("pack", 16, 1, 32),
                                ("raster", 255, 0, 128)):
        low, high = bytes((a,)), bytes((b,))
        word = low * 63 + high * 17 + low * 63 + high + low * 48
        clean = word * 65
        changed = high + clean[1:]
        damaged = changed[:-1] + high
        for name, data in (("clean", clean), ("first", changed), ("both", damaged)):
            payload = kind, initial, data
            expected = check(payload, (63, 80, 191, 192, 193, len(data) - 1))
            factors = tuple(candidate._spans(data))
            assert b"".join(w * count for w, count in factors) == data
            literal = sum(len(w) for w, _ in factors)
            assert literal == (len(word) if name == "clean" else len(data))
            retry, consumed, searches, verified = retry_one_run(payload, trial.direct)
            compare("retry", retry, expected, payload)
            if kind == "pack" and initial == 0 and name == "clean":
                # Starting empty, the first frame leaves 16 units open.
                # The one-pass proof must decline to replay this run.
                assert consumed == len(data) and verified == 0
            else:
                assert consumed == {"clean": 192, "first": 384, "both": 576}[name]
            print(kind, initial, name, "word bytes", literal, "retry loop bytes", consumed,
                  "retry finds", searches, "verified repeat bytes", verified)

    for actual, expected in saved:
        assert same(actual, expected)
    for kind, (jobs, size) in totals.items():
        print(kind, "jobs", jobs, "input bytes", size)
    print("guarded jobs", guarded, "retained complete replies", len(saved))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Supply trial.py and improved.py in that order")
    main(*sys.argv[1:])
