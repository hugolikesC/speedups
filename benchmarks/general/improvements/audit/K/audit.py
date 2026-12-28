"""Independent checks for ordered reports over fixed-width binary rows."""

import importlib.util
from itertools import product
from struct import pack
import sys


WIDTH = {"departures": 6, "cartons": 8, "signal": 16}
MIN_OPTION = -(1 << 31)
MAX_OPTION = (1 << 31) - 1


def load(name, path):
    # Both specified comparison sources were reviewed before loading.
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def records(data, width):
    return (data[i:i + width] for i in range(0, len(data), width))


def decode(tag, option, raw):
    # Decode big-endian fields directly, including signed samples.
    words = [256 * raw[i] + raw[i + 1] for i in range(0, len(raw), 2)]
    if tag == "departures":
        hours, minutes = divmod((words[1] + option) % 1440, 60)
        suffix = "  late" if raw[5] else ""
        return f"{hours:02d}:{minutes:02d}  R{words[0]:03d}  Bay {raw[4]}{suffix}"
    if tag == "cartons":
        x, y, z, mass = words
        return max(mass, -(-(option * x * y * z) // 1000000))
    if tag == "signal":
        samples = sorted((u ^ 32768) - 32768 for u in words)
        return samples[0] - option, samples[-1] - option
    raise ValueError(tag)


def reference(payload):
    tag, frames = payload
    return tuple(tuple(decode(tag, option, row) for row in records(data, WIDTH[tag]))
                 for option, data in frames)


def check_equal(expected, actual, path):
    if type(expected) is not type(actual):
        raise AssertionError((path, type(expected), type(actual)))
    if type(expected) is tuple:
        if len(expected) != len(actual):
            raise AssertionError((path, len(expected), len(actual)))
        for i, (a, b) in enumerate(zip(expected, actual)):
            check_equal(a, b, path + (i,))
    elif actual != expected:
        raise AssertionError((path, expected, actual))


def codes(data, width, maps):
    # Each selected column contributes a different group of bits.
    bits = 0
    for pos, table in maps:
        bits |= int.from_bytes(data[pos::width].translate(table), "little")
    return bits.to_bytes(len(data) // width, "little")


def compile_codes(data, width):
    unique = tuple(dict.fromkeys(records(data, width)))
    if len(unique) > 256:
        return None
    packed = b"".join(unique)
    maps = []
    shift = 0
    for pos in range(width):
        symbols = bytes(sorted(set(packed[pos::width])))
        size = (len(symbols) - 1).bit_length()
        if not size:
            continue
        if shift + size > 8:
            return None
        field = bytes(i << shift for i in range(len(symbols)))
        maps.append((pos, bytes.maketrans(symbols, field)))
        shift += size
    tags = codes(packed, width, maps)
    if len(set(tags)) != len(unique):
        raise AssertionError("non-unique constructed code")
    inverse = tuple(bytes.maketrans(tags, packed[pos::width]) for pos in range(width))
    return maps, tags, inverse, dict(zip(tags, unique))


def packed_demo(payload):
    """Single-option demonstration for the controlled reorder experiments."""
    tag, frames = payload
    width = WIDTH[tag]
    book = None
    count = 0
    replies = []
    for option, data in frames:
        if option != frames[0][0]:
            raise ValueError("expected one option")
        if book is None and len(data) >= width * 128:
            book = compile_codes(data, width)
            if book is not None:
                maps, known, inverse, source = book
                answers = {k: decode(tag, option, raw) for k, raw in source.items()}
                count += len(answers)
        if book is None:
            result = tuple(decode(tag, option, row) for row in records(data, width))
            count += len(result)
        else:
            keys = codes(data, width, maps)
            invalid = keys.translate(None, known) or any(
                keys.translate(table) != data[i::width] for i, table in enumerate(inverse))
            if invalid:
                # Keep the table. A failing frame gets exact per-record checks.
                fixed = []
                for key, raw in zip(keys, records(data, width)):
                    if source.get(key) == raw:
                        fixed.append(answers[key])
                    else:
                        fixed.append(decode(tag, option, raw))
                        count += 1
                result = tuple(fixed)
            else:
                result = tuple(answers[k] for k in keys)
        replies.append(result)
    return tuple(replies), count


def measured_rules(trial, candidate, payload, expected):
    """Count records reaching a rule. Never replace a module's functions."""
    tag, frames = payload
    layout, evaluate = candidate._rule(tag)
    calls = 0

    def counted(records_in, option):
        nonlocal calls
        batch = tuple(records_in)
        calls += len(batch)
        return evaluate(batch, option)

    check_equal(expected, candidate._reports(tag, frames, layout, counted), (tag, "counted"))
    layout, factory = trial._spec(tag)
    cached_calls = 0

    def build(option):
        rule = factory(option)

        def counted_rule(*fields):
            nonlocal cached_calls
            cached_calls += 1
            return rule(*fields)

        return counted_rule

    check_equal(expected, trial._memo(frames, layout, build, False), (tag, "row cache"))
    demo, compact_calls = packed_demo(payload)
    check_equal(expected, demo, (tag, "column codes"))
    return sum(map(len, expected)), cached_calls, calls, compact_calls


def row(tag, variant, step):
    first = (variant & 1) * step
    second = variant >> 1
    if tag == "departures":
        return pack(">HHBB", 100 + first, 1439, 2 + second, 0)
    if tag == "cartons":
        return pack(">4H", 100 + first, 200 + second, 100, 20)
    return pack(">8h", -100 + first, 200 + second, 0, 0, 0, 0, 0, 0)


def rotations(tag, step):
    option = {"departures": 1, "cartons": 1000000, "signal": MIN_OPTION}[tag]
    vocabulary = tuple(row(tag, i, step) for i in range(4))
    # Each group of four rotates by one place in either direction. Every
    # position changes and every snapshot is distinct, with identical counts.
    frames = []
    for phase in range(8):
        data = b"".join(vocabulary[(i + phase + 2 * (i // 4 < phase)) % 4]
                        for i in range(128))
        frames.append((option, data))
    if len(set(frames)) != len(frames):
        raise AssertionError("repeated rotation")
    return tuple(frames)


def paired(tag):
    control = rotations(tag, 2)
    opt, data = control[0]
    yield "separate bits", control
    yield "shared bit", rotations(tag, 1)
    yield "empty start", ((opt, b""),) + control
    changed = bytearray(data)
    # Change an unselected column, keeping the original projected key.
    changed[{"departures": 5, "cartons": 4, "signal": 15}[tag]] ^= 255
    yield "one exception", control[:1] + ((opt, bytes(changed)),) + control[1:]
    changed = bytearray(data)
    # Change both selected columns. Their raw exclusive-or stays unchanged.
    changed[1] ^= 4
    changed[4 if tag == "departures" else 3] ^= 4
    yield "paired collision", control[:1] + ((opt, bytes(changed)),) + control[1:]


def histories(tag):
    w = WIDTH[tag]
    zero, full = bytes(w), bytes([255]) * w
    alternating = bytes([128, 0, 127, 255]) * (w // 4) + bytes([128, 0]) * ((w % 4) // 2)
    yield "no frames", ()
    yield "limits", ((MIN_OPTION, b""), (MIN_OPTION, alternating), (MAX_OPTION, alternating),
                     (0, zero + full), (-1, zero + full), (1440, full + zero),
                     (0, full + zero), (MAX_OPTION, full), (MIN_OPTION, b""))
    # All 256 possible tags including zero, followed by one additional raw value.
    all_keys = tuple(bytes([i]) + zero[1:] for i in range(256))
    base = zero * 48 + b"".join(all_keys)
    reverse = b"".join(reversed(all_keys))
    yield "entire byte alphabet", ((0, base), (0, reverse), (0, zero), (0, b""),
                                  (0, base), (0, full + reverse), (0, base))
    yield "above capacity", ((1, base + full), (1, full + reverse), (1, base))
    # Exercise the interaction between a cached option, translation and invalidation.
    order = rotations(tag, 2)
    a, b, c = (pair[1] for pair in order[:3])
    foreign = full + c[w:]
    yield "returning options", ((0, a), (1, b), (0, b), (2, b), (1, foreign),
                                (0, foreign), (2, c), (1, a), (0, a), (2, a), (0, b))
    yield "thresholds", tuple((7, alternating * n) for n in
                              (127, 128, 129, 16, 17, 15, 1, 0, 128, 16, 0))


def ambiguous_splices():
    # The eight-row pads force the repair path even for empty middles.
    a, b = row("cartons", 0, 1), row("cartons", 3, 1)
    words = [a * 8 + b"".join(word) + b * 8
             for n in range(4) for word in product((a, b), repeat=n)]
    for i, old in enumerate(words):
        for j, new in enumerate(words):
            yield f"splice-{i}-{j}", ("cartons", ((17, old), (17, new), (17, old)))


def dirty_runs():
    # Clean byte runs can cross a record boundary even when both rows changed.
    base = row("departures", 0, 1) * 17
    frames = [(0, base)]
    for ends in product((0, 5), repeat=2):
        for middle in product((None, 0, 5), repeat=3):
            data = bytearray(base)
            for i, col in zip((0, 1, 8, 15, 16), (ends[0], *middle, ends[1])):
                if col is not None:
                    data[6 * i + col] ^= 1
            frames.extend(((0, bytes(data)), (0, base)))
    return "departures", tuple(frames)


def main():
    if len(sys.argv) != 3:
        raise SystemExit("Supply the original and improved module paths, in that order")
    trial = load("original", sys.argv[1])
    candidate = load("candidate", sys.argv[2])
    saved = []
    jobs = list(ambiguous_splices())
    jobs.append(("dirty runs", dirty_runs()))
    comparisons = []
    for tag in WIDTH:
        jobs.extend((tag + " " + name, (tag, frames)) for name, frames in histories(tag))
        for name, frames in paired(tag):
            comparisons.append((tag + " " + name, (tag, frames)))
    rows = 0
    for name, payload in jobs + comparisons:
        expected = reference(payload)
        rows += sum(map(len, expected))
        for fn in (trial.direct, trial.strong, candidate.improved):
            actual = fn(payload)
            check_equal(expected, actual, (name, fn.__name__))
            saved.append((expected, actual, name))
        tag, frames = payload
        prefix = len(frames) // 2
        check_equal(expected[:prefix], candidate.improved((tag, frames[:prefix])), (name, "prefix"))
    for expected, result, name in saved:
        check_equal(expected, result, (name, "retained"))
    print(len(jobs) + len(comparisons), "jobs,", rows, "row occurrences per complete pass")
    print("Case | full rows | cached rule calls | improved rule inputs | compact rule inputs")
    for name, payload in comparisons:
        print(name, *measured_rules(trial, candidate, payload, reference(payload)), sep=" | ")


if __name__ == "__main__":
    main()
