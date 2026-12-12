"""Compare wildcard voting cubes with optimized slicing and subset bitsets."""
from __future__ import annotations

import argparse
from operator import add
from random import Random

if __package__:
    from .bench import compare
    from .cohorts import _planes
    from .facets import Amount, Facets, _codes, _marginalize, _stride_bytes
else:
    from bench import compare
    from cohorts import _planes
    from facets import Amount, Facets, _codes, _marginalize, _stride_bytes


def classic(cells, width):
    """In-place arithmetic on native Python integers, starting from a copy."""
    out = list(cells)
    step = 1
    for _ in range(width):
        for base in range(0, len(out), step * 3):
            for i in range(base, base + step):
                out[i] += out[i + step] + out[i + step + step]
        step *= 3
    return out


def slices(cells, width):
    """Use strided or contiguous C-level slices, whichever needs fewer calls."""
    out = list(cells)
    step = 1
    for _ in range(width):
        stride = 3 * step
        if step <= len(out) // stride:
            for j in range(step):
                x, y, z = out[j::stride], out[j+step::stride], out[j+step+step::stride]
                out[j::stride] = map(add, x, map(add, y, z))
        else:
            for j in range(0, len(out), stride):
                x, y = out[j:j+step], out[j+step:j+2*step]
                out[j:j+step] = map(add, x, map(add, y, out[j+2*step:j+stride]))
        step *= 3
    return out


class SliceFacets(Facets):
    """Same parsing, validation and query interface, changing only the transform."""
    def _build(self, names, counts, sums):
        self.names = names
        self.width = len(names)
        self.bits = {name: 1 << i for i, name in enumerate(names)}
        self._code = _codes(self.width)
        self._shift = max(1, sum(counts).bit_length())
        self._low = (1 << self._shift) - 1
        cells = [count | w << self._shift for count, w in zip(counts, sums)]
        self._values = slices(cells, self.width)


class Subsets:
    """Cache all 2**d intersections on each side, without any 3**d table."""
    def __init__(self, width, triples):
        def prepare(masks):
            table = [(1 << len(triples)) - 1]
            for i in range(width):
                bit = masks[i] if i < len(masks) else 0
                table += [x & bit for x in table]
            return table
        self.yes = prepare(_planes([x for x, _, _ in triples]))
        self.no = prepare(_planes([x for _, x, _ in triples]))
        self.weights = [(1 << j, p) for j, p in
                        enumerate(_planes([w for _, _, w in triples])) if p]

    def query(self, yes, no):
        keep = self.yes[yes] & self.no[no]
        mass = 0
        if keep:
            for value, mask in self.weights:
                mass += value * (mask & keep).bit_count()
        return Amount(keep.bit_count(), mass)


def make_case(n, width, q, seed):
    rng = Random(seed)
    rows, queries = [], []
    for _ in range(n):
        y = rng.getrandbits(width)
        known = rng.getrandbits(width) | rng.getrandbits(width)
        rows.append((y & known, ~y & known, rng.getrandbits(8)))
    for _ in range(q):
        required = rng.getrandbits(width)
        bits = rng.getrandbits(width)
        queries.append((bits & required, ~bits & required))
    return rows, queries


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--trials", type=int, default=5)
    opt = ap.parse_args()
    if opt.trials <= 0:
        ap.error("positive trial count required")
    print("operation\twidth\trows\tqueries\tmethod\tbuild_us\tbatch_us\tsum_us")
    for width in (4, 6, 8, 10):
        count = 3 ** width
        # A worst-case lane size of 32 bits suffices even for 3**10 * 255.
        rng = Random(963 + width)
        cells = [rng.getrandbits(8) for _ in range(count)]
        size = _stride_bytes(sum(cells).bit_length())
        runs, times = compare({
            "scalar": lambda: classic(cells, width),
            "slice": lambda: slices(cells, width),
            "packed": lambda: _marginalize(cells, width, size),
        }, opt.trials, same=False)
        if runs["scalar"] != runs["slice"] or list(runs["packed"]) != runs["scalar"]:
            raise RuntimeError("inconsistent transform")
        for k, t in times.items():
            print(f"transform\t{width}\t0\t{count}\t{k}\t0.0\t{t:.1f}\t{t:.1f}")

    for n, width, q in [(128, 8, 48), (8192, 8, 48), (8192, 8, 2048)]:
        fields = [str(i) for i in range(width)]
        rows, queries = make_case(n, width, q, 37)
        engines, build = compare({
            "two_subsets": lambda: Subsets(width, rows),
            "slice": lambda: SliceFacets.from_codes(fields, rows),
            "packed": lambda: Facets.from_codes(fields, rows),
        }, opt.trials, same=False)
        _, run = compare({k: lambda obj=engine: [obj.query(a, b) for a, b in queries]
                          for k, engine in engines.items()}, opt.trials)
        for k, t in run.items():
            print(f"score\t{width}\t{n}\t{q}\t{k}\t{build[k]:.1f}\t{t:.1f}\t{build[k]+t:.1f}")


if __name__ == "__main__":
    main()
