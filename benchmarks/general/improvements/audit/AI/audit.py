"""Differential and permutation tests for independent byte streams."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import groupby, product
import sys


def load(name, source):
    spec = spec_from_file_location(name, source)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def waiting(stream):
    arrival = finish = total = 0
    for event in stream:
        gap, work = divmod(event, 16)
        arrival += gap
        start = max(arrival, finish)
        total += start - arrival
        finish = start + work + 1
    return total, finish - arrival


def wrap(stream):
    # Store the actual words on the open line instead of indexing breaks.
    line = []
    closed = 0
    for width in stream:
        if not width:
            line.clear()
            closed += 1
        else:
            if line and sum(line) + len(line) + width > 72:
                line.clear()
                closed += 1
            line.append(width)
    return closed, sum(line) + max(0, len(line) - 1)


def encode(stream):
    out = bytearray()
    for color, group in groupby(stream):
        length = sum(1 for _ in group)
        while length:
            size = min(255, length)
            out.extend((size, color))
            length -= size
    return bytes(out)


def exact(actual, expected):
    if type(actual) is not type(expected):
        return False
    if type(expected) is tuple:
        return len(actual) == len(expected) and all(
            exact(x, y) for x, y in zip(actual, expected))
    return actual == expected


def replace(base, indices, values):
    data = bytearray(base)
    for i, w in zip(indices, values):
        data[i] = w
    return bytes(data)


def batches():
    ragged = (b'', b'\0', b'\xff', b'\x02\x10', bytes(range(256)), b'',
              bytes(reversed(range(256))), b'\0' * 31, b'\0' * 32, b'\0' * 33)
    for tag in ("wrap", "queue", "pack"):
        yield "empty", tag, ()
        yield "ragged", tag, ragged + ragged[::-1]
        # Two disjoint clusters and an unrelated opening stream.
        a, b = bytes(128), b'\xff' * 128
        streams = (b'\x55' * 128, a, a[:-1] + b'\1', b, b[1:] + b'\0',
                   a, b'\2' + a[1:], a[1:] + b'\3', b)
        yield "cluster switches", tag, streams
        # Exactly eight and then nine differing bytes at length 128.
        yield "mask limits", tag, (a, b'\xff' * 8 + a[8:], b'\xff' * 9 + a[9:],
                                    b'\1' * 9 + a[9:], a[1:] + b'\x01', a)

    alphabet = (0, 1, 35, 36, 71, 72, 73, 254, 255)
    base = (bytes((1, 35, 36, 0, 255, 0, 72, 1)) * 8)
    for positions in ((30, 31, 32), (0, 36, 63)):
        stream_set = tuple(replace(base, positions, v) for v in product(alphabet, repeat=3))
        yield "width triples", "wrap", (base,) + stream_set + (stream_set[7], base)

    # Test both sides of the small-input cutoff and lane-width transitions.
    lengths = (63, 64, 91, 92, 1448, 1449, 23170, 23171)
    yield "maximum waits", "queue", tuple(b'\x0f' * n for n in lengths)
    yield "early drain", "queue", tuple(b'\0\xf0' + b'\x0f' * (n - 2)
                                         for n in lengths[:-2])
    for boundary in (31, 32, 33, 63, 64, 65, 127, 128, 129):
        base = b'\x0f' + b'\x10' * (boundary - 1) + b'\x20' * 15 + b'\x10' * 107
        yield "slack contraction", "queue", (base,) + tuple(
            replace(base, (0, boundary + 16), (x, y))
            for x, y in product((0, 1, 7, 14), (0, 31, 255)))

    for n in (254, 255, 256, 510):
        base = b'\0' * n + b'\xff' + b'\0' * n + b'\1' * n
        for positions in ((n-1, n, n+1), (0, n, 2*n+1)):
            yield "run seams", "pack", (base,) + tuple(
                replace(base, positions, colors) for colors in product((0, 1, 255), repeat=3))


def fresh_suffixes(data):
    """Proposed fallback. Compute every fresh-line suffix in one reverse pass."""
    n = len(data)
    answers = [None] * (n + 1)
    answers[n] = (0, 0)
    stop, charge = n, 0
    for i in range(n - 1, -1, -1):
        if not data[i]:
            stop, charge = i, 0
            continuation = i + 1
        else:
            charge += data[i] + 1
            # Admit one word even when oversized. Stop never moves right.
            while charge > 73 and stop > i + 1:
                stop -= 1
                charge -= data[stop] + 1
            if stop == n:
                answers[i] = (0, charge - 1)
                continue
            continuation = stop + 1 if data[stop] == 0 else stop
        count, column = answers[continuation]
        answers[i] = (1 + count, column)
    return answers


def finish_tail(data, table, start, state):
    """After the final edit, consume at most one unfinished line."""
    breaks, col = state
    if col:
        while start < len(data):
            width = data[start]
            if not width or col + width + 1 > 72:
                breaks += 1
                if not width:
                    start += 1
                break
            col += width + 1
            start += 1
        else:
            return breaks, col
    more, end = table[start]
    return breaks + more, end


def check_tail():
    checked = 0
    for sample in product((0, 1, 35, 36, 72, 73, 255), repeat=3):
        data = bytes(sample)
        table = fresh_suffixes(data)
        for i in range(4):
            if not exact(table[i], wrap(data[i:])):
                raise AssertionError(("fresh suffix", sample, i))
            for width in (0, 1, 36, 72, 255):
                prefix = data[:i] + bytes((width,))
                got = finish_tail(data, table, i, wrap(prefix))
                if not exact(got, wrap(prefix + data[i:])):
                    raise AssertionError(("tail", sample, i, width))
                checked += 1
    return checked


def main(original_path, improved_path):
    functions = (load("original", original_path).direct,
                 load("proposal", improved_path).improved)
    reference = {"queue": waiting, "wrap": wrap, "pack": encode}
    totals = {tag: [0, 0] for tag in reference}
    saved = []

    def run(label, tag, streams):
        totals[tag][0] += 1
        totals[tag][1] += len(streams)
        expected = tuple(map(reference[tag], streams))
        for fn in functions:
            result = fn((tag, streams))
            where = label, tag, fn.__name__
            if type(result) is not tuple or len(result) != len(expected):
                raise AssertionError((where, "invalid outer answer", type(result)))
            for j, (got, want) in enumerate(zip(result, expected)):
                if not exact(got, want):
                    raise AssertionError((where, j, len(streams[j]), got, want))
            saved.append((where, result, expected))
        return expected

    for case in batches():
        run(*case)

    # Same streams and edit distances. Only the choice of anchor changes.
    n = 2048
    rare = bytes([35]) * n
    common = tuple(bytes([w]) + rare[1:] for w in range(37, 69))
    first = run("minority first", "wrap", (rare,) + common)
    second = run("majority first", "wrap", common + (rare,))
    if not exact(first[1:] + first[:1], second):
        raise AssertionError("permutation changed a reply")
    for anchor in (rare, common[0]):
        suffixes = fresh_suffixes(anchor)
        for data, answer in zip((rare,) + common, first):
            got = finish_tail(anchor, suffixes, 1, (0, data[0]))
            if not exact(got, answer):
                raise AssertionError(("displaced break", anchor[0], data[0], got))
    checked = check_tail()
    for where, result, expected in saved:
        if not exact(result, expected):
            raise AssertionError((where, "changed saved reply"))
    print("PASS", len(saved), "saved batches across both methods")
    for tag, (count, streams) in totals.items():
        print(tag, count, "batches,", streams, "stream answers per method")
    print("Tail checks", checked, "small and", 2 * len(first), "long")
    print("Derived unchanged break events in the two orders",
          len(common) * (n // 2), "and", len(common) - 1 + n // 2 - 1)


if __name__ == "__main__":
    main(*sys.argv[1:])
