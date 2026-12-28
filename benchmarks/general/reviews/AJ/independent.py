"""Run alone, or supply the reviewed directory to include its experiment.remap."""

from dataclasses import dataclass
from functools import reduce
from random import Random
import sys


@dataclass
class Work:
    lengths: int = 0
    inspections: int = 0
    translates: int = 0
    mapped: int = 0
    extra_bytes: int = 0
    appended: int = 0
    stage_reads: int = 0
    slots: int = 0
    hits_and_misses: int = 0
    stores: int = 0

    def size(self, block):
        self.lengths += 1
        return len(block)

    def translate(self, source, table):
        out = source.translate(table)
        self.translates += 1
        self.mapped += len(out)
        return out

    def writes(self):
        return self.mapped + self.extra_bytes + self.appended


def lazy(blocks, tables, work=None):
    """Independent competitor. Resolve each observed symbol once per call."""
    if work is None:
        work = Work()
    if not blocks:
        return []
    cache = [None] * 256
    work.slots = 256
    result = []
    for block in blocks:
        out = bytearray()
        for symbol in block:
            value = cache[symbol]
            work.hits_and_misses += 1
            if value is None:
                value = symbol
                for table in tables:
                    value = table[value]
                    work.stage_reads += 1
                cache[symbol] = value
                work.stores += 1
            out.append(value)
            work.appended += 1
        result.append(out)
    return result


def prefix(blocks, tables, work=None):
    """Price direct, full-alphabet and reachable-prefix schedules."""
    if work is None:
        work = Work()
    b, p = len(blocks), len(tables) - 1
    if not b:
        return []
    apply = work.translate
    if not p:
        return [apply(block, tables[0]) for block in blocks]

    # Get min(N, 256). Each unmeasured block is nonempty.
    bound = b
    for block in blocks:
        if bound >= 256:
            break
        bound += work.size(block) - 1

    # For one 256-byte record either direct or full uses the same calls and bytes.
    limit = min(bound, 256)
    first = tables[0]
    if p * (limit - 1) > 770:
        work.inspections += 2
        lower = 1 + max(first[0], first[-1])
        if p * (limit - lower) > 770:
            work.inspections += 256
            r = max(first) + 1
            if p * (limit - r) > 770:
                tail = iter(tables)
                next(tail)
                short = next(tail)[:r]
                work.extra_bytes += len(short)
                suffix = reduce(apply, tail, short)
                padded = suffix.ljust(256, b"\x00")
                work.extra_bytes += len(padded)
                final = apply(first, padded)
                return [apply(block, final) for block in blocks]

    if limit == 256:
        final = reduce(apply, tables)
        return [apply(block, final) for block in blocks]
    return [reduce(apply, tables, block) for block in blocks]


def conveyors(escaped=False):
    """Group 16x16 pickup addresses into 4x4 zones, then rotate conveyor lines."""
    entry = bytearray((x // 64) * 4 + (x % 16) // 4 for x in range(256))
    if escaped:
        # Encode zone 7 as 255 instead, undoing the change in the first move.
        entry = entry.replace(b"\x07", b"\xff")
    tables = [entry]
    rng = Random(2)
    for turn in range(31):
        line = rng.randrange(4)
        shift = 1 + rng.randrange(3)
        move = bytearray()
        for x in range(256):
            zone = 7 if escaped and turn == 0 and x == 255 else x % 16
            row, col = divmod(zone, 4)
            if turn % 2 == 0 and row == line:
                col = (col + shift) % 4
            if turn % 2 == 1 and col == line:
                row = (row + shift) % 4
            move.append(row * 4 + col)
        tables.append(move)
    return tables


def oracle(blocks, tables):
    answer = []
    for block in blocks:
        out = block.copy()
        for table in tables:
            for i, value in enumerate(out):
                out[i] = table[value]
        answer.append(out)
    return answer


def validate(out, expected, blocks, tables):
    assert type(out) is list and out == expected
    assert all(type(x) is bytearray for x in out)
    assert len({id(x) for x in out}) == len(out)
    assert not {id(x) for x in out}.intersection(map(id, (*blocks, *tables)))


def compare(name, blocks, tables, reviewed):
    expected = oracle(blocks, tables)
    b, n, k = len(blocks), sum(map(len, blocks)), len(tables)
    before = list(map(bytes, (*blocks, *tables)))
    methods = [("lazy", lazy), ("prefix", prefix)]
    if reviewed is not None:
        methods.append(("reviewed", reviewed))
    for method, run in methods:
        w = Work()
        result = run(blocks, tables, w)
        validate(result, expected, blocks, tables)
        assert before == list(map(bytes, (*blocks, *tables)))
        if method == "lazy":
            assert w.stores == len(set().union(*blocks))
            assert w.stage_reads == k * w.stores and w.writes() == n
        else:
            best = min((k * n, k * b), (n + 256 * (k - 1), b + k - 1))
            assert (w.writes(), w.translates) <= best
            assert w.lengths <= min(255, b)
            if method == "reviewed":
                assert (w.writes(), w.translates) == best
            else:
                r = max(tables[0]) + 1
                assert bool(w.extra_bytes) == ((k - 1) * (min(n, 256) - r) > 770)
                if w.extra_bytes:
                    assert w.writes() == n + 512 + r * (k - 1)
                    assert w.writes() + w.inspections < best[0]
        if name:
            print(name, b, n, k, k * n, method, w.writes(), *vars(w).values())


def stale(run):
    tables = conveyors()
    block = bytearray(range(256))
    blocks = [block, block, tables[0]]
    saved = []
    for turn in range(5):
        expected = oracle(blocks, tables)
        out = run(blocks, tables, Work())
        validate(out, expected, blocks, tables)
        saved.append((out, expected))
        block[turn] ^= 255
        tables[0][turn] = 255
        tables[-1][turn] ^= 19
        tables[1], tables[2] = tables[2], tables[1]
    del blocks, block, tables
    assert len({id(x) for out, _ in saved for x in out}) == 15
    for out, expected in saved:
        assert out == expected
        out[0][0] ^= 1
        assert out[1:] == expected[1:]
    for out, expected in saved:
        assert out[0][0] == expected[0][0] ^ 1


def main(reviewed=None):
    tables = conveyors()
    escaped = conveyors(True)
    rows = [bytearray(range(i, i + 16)) for i in range(0, 256, 16)]
    assert oracle(rows, tables) == oracle(rows, escaped)
    assert oracle(rows, tables) != oracle(rows, tables[::-1])
    print("case B N k direct_bytes method writes", *vars(Work()))
    compare("small", rows[:4], tables, reviewed)
    compare("all", rows, tables, reviewed)
    compare("relabeled", rows, escaped, reviewed)
    rng = Random(1)
    wide = rows + [bytearray(rng.randrange(256) for _ in range(16)) for _ in range(240)]
    hot = [bytearray(rng.choice((0, 69, 138, 255)) for _ in range(64)) for _ in range(64)]
    compare("wide", wide, tables, reviewed)
    compare("hot", hot, tables, reviewed)
    compare("shallow", [bytearray([x]) for x in range(255)], tables[:2], reviewed)

    for run in (lazy, prefix, reviewed):
        if run is not None:
            stale(run)

    rng = Random(1)
    for k in (1, 2, 4, 5, 8, 32):
        for r in (1, 7, 16, 63, 128, 255, 256):
            first = bytearray(rng.randrange(r) for _ in range(256))
            first[101] = r - 1
            program = (first,) + tuple(
                bytearray(rng.randrange(256) for _ in range(256)) for _ in range(k - 1)
            )
            boundary = r + 770 // max(1, k - 1)
            for n in (0, 1, 255, 256, 257, boundary, boundary + 1):
                payload = bytearray(rng.randrange(256) for _ in range(n))
                compare(None, (payload,) if n else (), program, reviewed)
                compare(None, [payload[i:i + 1] for i in range(n)], program, reviewed)
    print("Differential, ownership and accounting checks passed.")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        main()
    elif len(sys.argv) == 2:
        sys.path.insert(0, sys.argv[1])
        from experiment import remap

        def reviewed(blocks, tables, work):
            result = remap(blocks, tables)
            assert result == remap(blocks, tables, work.translate, work.size)
            return result

        main(reviewed)
    else:
        raise SystemExit("Optional argument is the reviewed directory.")
