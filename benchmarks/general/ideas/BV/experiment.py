"""Batch byte remapping. Run this file for differential checks and byte counts."""

from functools import reduce


def direct(blocks, tables, _op=bytearray.translate):
    """Apply the built-in operations in order, keeping every record separate."""
    if len(tables) == 1:
        table = tables[0]
        return [_op(block, table) for block in blocks]
    return [reduce(_op, tables, block) for block in blocks]


def fused(blocks, tables, _op=bytearray.translate):
    """Run the whole program on the alphabet, then one pass per record."""
    table = reduce(_op, tables)
    return [_op(block, table) for block in blocks]


def remap(blocks, tables, _op=bytearray.translate, _size=len):
    """Map a batch of nonempty bytearrays through one or more 256-byte tables."""
    count = len(blocks)
    if not count or len(tables) == 1:
        return direct(blocks, tables, _op)
    if count == 1:
        block = blocks[0]
        if _size(block) <= 256:
            return [reduce(_op, tables, block)]
        return [_op(block, reduce(_op, tables))]

    # Each record contributes at least one byte, even before inspection.
    if count < 256:
        rest = iter(blocks)
        first = _size(next(rest))
        if first + count - 1 < 256 and first + sum(map(_size, rest)) < 256:
            return direct(blocks, tables, _op)
    return fused(blocks, tables, _op)


def _programs():
    # Each stage is an input to the method. Preserve every rounding step.
    tones = (
        bytearray(max(0, x - 12) for x in range(256)),
        bytearray(min(255, x * 5 // 4) for x in range(256)),
        bytearray((x * x + 127) // 255 for x in range(256)),
        bytearray(x // 17 * 17 for x in range(256)),
    )
    # Fixed-width catalog fields. Separators and case change independently.
    fields = (
        bytearray(range(256)).lower(),
        bytearray(bytearray.maketrans(b'_./', b'---')),
        bytearray(bytearray.maketrans(b'\t-', b'  ')),
    )
    # Machine event codes -> family -> queue -> staffing category.
    queues = (
        bytearray(x >> 3 for x in range(256)),
        bytearray((3 * (x % 32) + 1) % 7 for x in range(256)),
        bytearray((0, 2, 1, 1, 3, 2, 0)[x % 7] for x in range(256)),
    )
    return tones, fields, queues


class _Meter:
    """Observe actual translate results without making extra payload copies."""

    def __init__(self):
        self.writes = []
        self.probes = 0

    def translate(self, source, table):
        out = source.translate(table)
        assert out is not source and len(out) == len(source)
        self.writes.append(len(out))
        return out

    def size(self, block):
        self.probes += 1
        return len(block)


def _demo(name, blocks, tables):
    lengths = [len(b) for b in blocks]
    k = len(tables)
    plain, forced, gated = _Meter(), _Meter(), _Meter()
    expected = direct(blocks, tables, plain.translate)
    assert fused(blocks, tables, forced.translate) == expected
    result = remap(blocks, tables, gated.translate, gated.size)
    assert result == expected == remap(blocks, tables) == direct(blocks, tables)
    assert plain.writes == [n for n in lengths for _ in tables]
    assert forced.writes == [256] * (k - 1) + lengths
    use_table = k > 1 and sum(lengths) >= 256 + (len(blocks) == 1)
    assert gated.writes == (forced.writes if use_table else plain.writes)
    assert gated.probes <= 255
    setup = k - 1 if use_table else 0
    print(name, len(blocks), sum(lengths), k, gated.probes,
          sum(plain.writes), sum(forced.writes), sum(gated.writes[:setup]),
          sum(gated.writes[setup:]), len(plain.writes), len(gated.writes))


def _main():
    tones, fields, queues = _programs()
    print("case records bytes stages probes direct_B forced_B setup_B pass_B direct_calls chosen_calls")
    _demo("tones", [bytearray(range(256)) * 256], tones)
    _demo("fields", [bytearray(f"A_{i:04d}/X", "ascii") for i in range(1024)], fields)
    _demo("queues", [bytearray((17 * i + 39 * j) % 256 for j in range(64))
                     for i in range(64)], queues)
    _demo("tiny", [bytearray(range(32))], tones)
    _demo("deep", [bytearray([7])], tones * 16)
    _demo("almost", [bytearray([i]) for i in range(255)], tones[:2])
    _demo("tie", [bytearray(range(256))], tones)
    _demo("boundary", [bytearray([i]) for i in range(256)], tones)
    _demo("split", [bytearray(254), bytearray(1), bytearray(1)], tones)
    _demo("single", [bytearray(4096)], tones[:1])


if __name__ == "__main__":
    _main()
