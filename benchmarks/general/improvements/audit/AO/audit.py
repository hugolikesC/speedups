"""Differential tests for byte expansion and an RGB alias experiment."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys


def load(name, filename):
    # Both supplied modules were inspected before import. Use reviewed files.
    spec = spec_from_file_location(name, filename)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(payload):
    kind, settings, data = payload
    out = bytearray()
    if kind == "rgb":
        for code in data:
            color = settings[code]
            out.extend((color >> 16, (color >> 8) & 255, color & 255))
    elif kind == "octal":
        for code in data:
            out.extend((92, 48 + code // 64, 48 + code // 8 % 8, 48 + code % 8))
    elif kind == "sensor":
        zero, gain = settings
        for code in data:
            high, low = divmod((code - zero) * gain, 256)
            out.extend((low, high % 256))
    elif kind == "varint":
        for code in data:
            remaining = code
            while remaining >= 128:
                out.append(128 + remaining % 128)
                remaining //= 128
            out.append(remaining)
    else:
        raise ValueError(kind)
    return bytes(out)


def equivalent_period(palette, data):
    """Find a period in the emitted color sequence, with bounded scratch space."""
    if len(data) < 512:
        return None
    first = {}
    canonical = bytes(first.setdefault(color, i) for i, color in enumerate(palette))
    if len(first) == 256:
        return None
    head = data[:512].translate(canonical)
    step = head.find(head[:256], 1)
    if step < 1:
        return None
    unit = head[:step]
    block = unit * (2048 // step)
    # A whole number of units per block keeps the phase constant.
    for start in range(0, len(data), len(block)):
        part = data[start:start + len(block)].translate(canonical)
        if part != block[:len(part)]:
            return None
    return unit


def alias_demo(palette, data, target):
    unit = equivalent_period(palette, data)
    if unit is None:
        return target.improved(("rgb", palette, data)), None
    colors = target.improved(("rgb", palette, unit))
    copies, extra = divmod(len(data), len(unit))
    if not extra:
        return colors * copies, len(unit)
    # Assemble with bounded references, as in the submitted repetition method.
    span = (copies + 63) // 64
    groups, spare = divmod(copies, span)
    pieces = [colors * span] * groups + [colors * spare, colors[:3 * extra]]
    return b"".join(pieces), len(unit)


def require(label, who, got, expected):
    if type(got) is not bytes or got != expected:
        at = None
        if isinstance(got, bytes):
            at = next((i for i, (x, y) in enumerate(zip(got, expected)) if x != y),
                      min(len(got), len(expected)))
        raise AssertionError((label, who, type(got), "first difference", at))


def boundaries():
    distinct = tuple((i << 16) | ((255 - i) << 8) | (i ^ 85) for i in range(256))
    gray = tuple(i * 0x010101 for i in range(256))
    formats = (("rgb", distinct), ("rgb", gray), ("octal", None),
               ("sensor", (0, 128)), ("sensor", (255, 128)),
               ("sensor", (121, 1)), ("varint", None))
    for j, (kind, settings) in enumerate(formats):
        for size in (0, 1, 15, 16, 17, 255, 256, 511, 512, 513):
            data = (bytes(range(256)) * 3)[:size]
            yield ("length", j, size), (kind, settings, data)
        for p in (1, 2, 15, 16, 17, 127, 255, 256, 257):
            unit = b"\xff" + bytes((37 * i + 7) % 255 for i in range(p - 1))
            count = max(3, 512 // p + 1)
            whole = unit * count
            for tag, tail in enumerate((b"", unit[:p // 2], b"\x00", unit[:-1] + b"\x00")):
                yield ("tail", j, p, tag), (kind, settings, whole + tail)
            changed = bytearray(whole)
            changed[len(whole) // 2] ^= 1
            yield ("interior", j, p), (kind, settings, bytes(changed))


def counter_words():
    # Combine the two possible padding values, the high-byte tag, the
    # escape marker, a high code and an ordinary low code in every order.
    for digits in product((0, 1, 2, 127, 128, 255), repeat=4):
        word = bytes(digits)
        yield ("counter", digits), ("varint", None, word)
        yield ("counter tail", digits), ("varint", None, word * 129 + b"\xff\x00\x7f")


def aliases():
    palette = tuple(0x030201 + (i % 32) * 0x070504 for i in range(256))
    # Independently change eight positions to output-equivalent indices.
    base = bytes(range(8)) * 70
    for choice in range(256):
        data = bytearray(base)
        for bit in range(8):
            if choice & (1 << bit):
                data[288 + 17 * bit] += 32
        yield ("equivalence", choice), ("rgb", palette, bytes(data))

    base = bytes(range(32)) * 256 + bytes(range(17))
    one = base[:4096] + b"\x20" + base[4097:]
    # Bank zero occurs only in the first row, defeating the raw prefix probe.
    banked = bytes(x if i < 32 else x + 32 * (1 + (i // 32 - 1) % 7)
                   for i, x in enumerate(base))
    bad = palette[:32] + (palette[32] ^ 1,) + palette[33:]
    yield "base", ("rgb", palette, base)
    yield "one equivalent edit", ("rgb", palette, one)
    yield "changing banks", ("rgb", palette, banked)
    yield "one color bit changed", ("rgb", bad, one)
    yield "last pixel changed", ("rgb", palette, banked[:-1] + bytes((banked[-1] ^ 1,)))


def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage: audit.py trial.py improved.py")
    original = load("original_expansion", sys.argv[1])
    target = load("reviewed_expansion", sys.argv[2])
    saved = []
    alias_hits = rgb_checks = total = 0
    baseline = None
    print("RGB input               size    raw codes   demo codes   output")
    for suite in (boundaries, counter_words, aliases):
        for label, payload in suite():
            kind, settings, data = payload
            expected = reference(payload)
            answers = [("direct", original.direct(payload)),
                       ("improved", target.improved(payload))]
            if kind == "rgb":
                demo, width = alias_demo(settings, data, target)
                answers.append(("alias demo", demo))
                rgb_checks += 1
                alias_hits += width is not None
                if suite is aliases:
                    if label == ("equivalence", 0) or label == "base":
                        baseline = expected
                    if label in ("one color bit changed", "last pixel changed"):
                        if expected == baseline or width is not None:
                            raise AssertionError(("missed real change", label))
                    elif expected != baseline or width is None:
                        raise AssertionError(("lost equivalence", label))
                    if isinstance(label, str):
                        unit, _, tail = target._repeat_unit(data)
                        raw = len(unit) + len(tail)
                        used = raw if width is None else width
                        print(f"{label:<22}{len(data):6d}{raw:13d}{used:13d}{len(expected):9d}")
            for name, answer in answers:
                require(label, name, answer, expected)
            saved.append((label, expected, answers))
            total += 1

    retained = 0
    for label, expected, answers in reversed(saved):
        for name, answer in answers:
            require(label, name, answer, expected)
            retained += 1
    print(f"Passed {total} direct and improved comparisons with the independent encoder.")
    print(f"Verified {rgb_checks} RGB demonstrations with {alias_hits} accepted periods.")
    print(f"Rechecked {retained} retained byte strings.")


if __name__ == "__main__":
    main()
