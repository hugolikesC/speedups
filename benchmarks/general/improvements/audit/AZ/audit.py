"""Check full overlapping-window replies and a periodic byte projection."""

import importlib.util
import sys
from itertools import product


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(payload):
    if len(payload) == 3:
        data, arg, windows = payload
        operation = "expand"
    else:
        operation, data, arg, windows = payload
    result = []
    for a, b in windows:
        if operation == "rises":
            events = []
            below = a > 0 and data[a - 1] < arg
            for i in range(a, b):
                if below and data[i] >= arg:
                    events.append(i)
                below = data[i] < arg
            result.append(tuple(events))
            continue
        buf = bytearray()
        for i in range(a, b):
            item = data[i]
            if operation in ("expand", "rgb"):
                buf.extend(arg[item])
            elif operation == "sales":
                number, qty, price, void = item
                if not void:
                    buf.extend(f"{number},{qty},{qty * price}\n".encode("ascii"))
            elif operation == "upper":
                buf.append(item - 32 if 97 <= item <= 122 else item)
            else:
                raise ValueError(operation)
        result.append(bytes(buf))
    return tuple(result)


def same(expected, actual):
    if type(expected) is not type(actual):
        return False
    if type(expected) is tuple:
        return len(expected) == len(actual) and all(
            same(a, b) for a, b in zip(expected, actual))
    return expected == actual


def failure(method, payload, expected):
    try:
        actual = method(payload)
    except Exception as error:
        return repr(error)
    if not same(expected, actual):
        return type(actual).__name__, actual
    return None


def report_failure(method, payload):
    # Keep a reproducible subset of the original queries, preserving order.
    prefix, windows = payload[:-1], payload[-1]
    for i in reversed(range(len(windows))):
        candidate = windows[:i] + windows[i + 1:]
        reduced = prefix + (candidate,)
        if failure(method, reduced, reference(reduced)) is not None:
            windows = candidate
    small = prefix + (windows,)
    expected = reference(small)
    raise AssertionError((method.__name__, small, expected,
                          failure(method, small, expected)))


def all_windows(n):
    return tuple((a, b) for a in range(n + 1) for b in range(a, n + 1))


def expansions():
    book = (b"", b"u", b"uv") + (b"",) * 253
    pairs = all_windows(3)
    for items in product(range(3), repeat=3):
        for pair in product(pairs, repeat=2):
            yield bytes(items), book, pair
    yield b"", book, ()
    yield b"", book, ((0, 0),) * 3


def crossings():
    for bits in product((0, 255), repeat=5):
        for mask in range(32):
            # A gap needs a real predecessor even when its neighbors differ.
            selected = tuple((i, i + 1) for i in reversed(range(5)) if mask >> i & 1)
            yield "rises", bytes(bits), 255, selected + selected[:1]
    for n in (23, 24, 25, 65):
        signal = bytes(n - 1) + b"\xff"
        for threshold in (-10**20, 0, 1, 255, 256, 10**20):
            yield "rises", signal, threshold, ((n - 1, n), (0, 1), (0, n), (1, n), (0, n))
    # This join has a false rise between strips and a true one within a strip.
    yield "rises", b"\0\0\0\xff\xff\0\xff", 1, ((4, 5), (1, 2), (6, 7), (0, 1))


def plans():
    for d in (2, 3, 4, 5, 8):
        for n in sorted({x + step for x in (2 * d * d, 8 * d) for step in (-1, 0, 1)}):
            # Starts on a deleted margin alternate between right ranks.
            full = tuple((3 + i, 3 + n - i % 3) for i in range(d))
            windows = full[::-1] + ((4, 4), full[-1], full[0])
            raw = bytes(d + 3) + b"\1" * (n - d) + b"\0"
            for entry in (b"x", b"word"):
                yield raw, (b"", entry) + (b"",) * 254, windows
            rows = tuple((i - 5, i % 7 - 3, 10**18 + i, x == 0)
                         for i, x in enumerate(raw))
            yield "sales", rows, None, windows
    for width in range(10):
        book = tuple(bytes((17 * i + 67 * lane) % 256 for lane in range(width))
                     for i in range(256))
        data = bytes(range(100))
        for n in (31, 32, 33):
            windows = ((55, 55 + n - 11), (0, 11), (3, 5), (4, 4), (0, 11))
            yield data, book, windows
            if width == 3:
                yield "rgb", data, book, windows
    for size in (256, 512):
        text = bytes(range(256)) * (size // 256)
        for width in (63, 64, 65):
            yield "upper", text, None, tuple((a, a + width) for a in (32, 97, 32, 165))
    for op, empty, arg in (("sales", (), None), ("upper", b"", None),
                           ("rgb", b"", (b"RGB",) * 256), ("rises", b"", 100)):
        yield op, empty, arg, ()
        yield op, empty, arg, ((0, 0), (0, 0))


def phase_slices(packed, spans):
    """Try one period witness on an already packed byte group."""
    # Repeated widths bound how many copied bytes a period could save.
    last = {}
    possible = 0
    period = len(packed) + 1
    for left, right in sorted(set(spans)):
        width = right - left
        if width:
            if width in last:
                period = min(period, left - last[width])
                possible += width
            last[width] = left
    size = len(packed)
    certified = (possible >= size and 2 * period <= size and
                 packed.startswith(memoryview(packed)[period:]))
    if not certified:
        period = size + 1
    saved = {}
    outputs = []
    for left, right in spans:
        key = (left % period, right - left)
        if key not in saved:
            saved[key] = packed[left:right]
        outputs.append(saved[key])
    return tuple(outputs), period if certified else None


def periodic_export(d, defect):
    # The position-dependent split and discarded tag distinguish all records.
    tile = bytes(range(64))
    book = [b""] * 256
    for split in range(1, 64):
        book[split] = tile[:split]
        book[64 + split] = tile[split:]
    bad_split = 1 + d % 63
    book[128] = tile[bad_split:-1] + b"\xff"
    raw = bytearray()
    cuts = [0]
    for i in range(2 * d - 1):
        split = 1 + i % 63
        suffix = 128 if defect and i == d else split + 64
        raw.extend((split, 129 + i // 63, suffix))
        if i % 2:
            raw.append(0)
        cuts.append(len(raw))
    windows = tuple((cuts[i], cuts[i + d]) for i in reversed(range(d)))
    return bytes(raw), tuple(book), windows


def packed_projection(payload):
    data, book, windows = payload
    packed = bytearray()
    offsets = [0]
    for code in data:
        packed.extend(book[code])
        offsets.append(len(packed))
    spans = tuple((offsets[a], offsets[b]) for a, b in windows)
    return phase_slices(bytes(packed), spans)


def distinct_reply_volume(replies):
    # All answers remain live. Count each immutable object once.
    unique = {}
    for reply in replies:
        unique[id(reply)] = len(reply)
    return sum(unique.values())


def partial_tiles():
    # Multiple phases, an incomplete final tile and one-byte perturbations
    # at every location, including bytes outside some individual queries.
    for p in range(2, 8):
        original = (bytes(range(p)) * 8)[:-1]
        spans = tuple((i * p + phase, (i + 2) * p + 2 * phase)
                      for i in range(4) for phase in range(p))
        spans = spans[::-1] + ((0, 0), spans[0])
        yield original, spans, p
        for i in range(len(original)):
            yield original[:i] + b"\xff" + original[i + 1:], spans, None


def main(trial_path, improved_path):
    direct = load("trial", trial_path).direct
    improved = load("proposal", improved_path).improved
    retained = []

    def verify(payload):
        truth = reference(payload)
        for method in (direct, improved):
            try:
                actual = method(payload)
            except Exception:
                report_failure(method, payload)
            if not same(truth, actual):
                report_failure(method, payload)
            retained.append((truth, actual))
        return actual

    for tests in (expansions, crossings, plans):
        count = 0
        for payload in tests():
            verify(payload)
            count += 1
        print(tests.__name__, count)

    for d in (12, 48, 96):
        for defect in (False, True):
            job = periodic_export(d, defect)
            actual = verify(job)
            projected, witness = packed_projection(job)
            if not same(actual, projected) or witness != (None if defect else 64):
                raise AssertionError(("period check", d, defect, witness))
            print("windows", d, "defect", defect, "period", witness,
                  "proposed bytes", distinct_reply_volume(actual),
                  "phase bytes", distinct_reply_volume(projected))

    tile = b"alpha-beta-0123!"
    d = 48
    text = b"".join(tile if i % 2 else tile.upper() for i in range(2 * d - 1))
    windows = tuple((i * len(tile), (i + d) * len(tile)) for i in range(d))
    actual = verify(("upper", text, None, windows))
    projected, witness = phase_slices(text.upper(), windows)
    if not same(actual, projected) or witness != len(tile):
        raise AssertionError("uppercase phase check")
    print("upper windows", d, "period", witness, "proposed bytes",
          distinct_reply_volume(actual), "phase bytes", distinct_reply_volume(projected))

    checks = 0
    for size in range(8):
        spans = all_windows(size)
        for chars in product((0, 1), repeat=size):
            data = bytes(chars)
            expected = tuple(data[a:b] for a, b in spans)
            if not same(expected, phase_slices(data, spans)[0]):
                raise AssertionError(("phase slices", data))
            checks += 1
    for data, spans, wanted in partial_tiles():
        expected = tuple(data[a:b] for a, b in spans)
        actual, witness = phase_slices(data, spans)
        if not same(expected, actual) or witness != wanted:
            raise AssertionError(("partial tile", data, wanted, witness))
        checks += 1
    print("additional projection checks", checks)
    for truth, actual in retained:
        if not same(truth, actual):
            raise AssertionError("a retained reply changed")
    print("payloads", len(retained) // 2, "retained replies", len(retained), "all passed")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Supply the reviewed trial.py and improved.py in that order.")
    main(sys.argv[1], sys.argv[2])
