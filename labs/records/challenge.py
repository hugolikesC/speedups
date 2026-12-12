"""Search sparse literals in shared-header rows. Run with Python 3.10+."""
from argparse import ArgumentParser
from bisect import bisect_right
from itertools import accumulate, islice
from platform import machine, python_implementation, python_version
from random import Random
from statistics import median
from time import perf_counter_ns

if __package__:
    from .batches import PrefixBatch
    from .crossings import search as crossing_search
else:
    from batches import PrefixBatch
    from crossings import search as crossing_search


def _split(head, word):
    # For a crossing using q header units, word[q-1] must equal head[-1].
    limit = min(len(head), len(word) - 1)
    q = word.rfind(head[-1:], 0, limit) + 1 if limit else 0
    # Tighten the bound cheaply when the last header unit is common.
    for _ in range(8):
        if not q or q > 512 or head.endswith(word[:q]):
            break
        q = word.rfind(head[-1:], 0, q-1) + 1
    return q


class Packed:
    """Index tails in one additional buffer. Positions follow PrefixBatch."""

    def __init__(self, head, tails):
        self.batch = PrefixBatch(head, tails)
        self.text = head[:0].join(self.batch.tails)
        self.ends = tuple(accumulate(map(len, self.batch.tails)))

    def find(self, word):
        head, text, ends = self.batch.prefix, self.text, self.ends
        if type(word) is not type(head):
            raise TypeError("word and rows must have the same type")
        hit = head.find(word)
        out = [hit] * len(ends)
        if hit >= 0:
            return out
        # Every match has this nonempty suffix wholly inside a tail.
        shift = _split(head, word)
        suffix = word[shift:]
        p = text.find(suffix)
        bridges = {}
        probes = 0
        while p >= 0:
            i = bisect_right(ends, p)
            probes += 1
            if (probes >= 32 and probes * 8 > i) or len(bridges) >= 32:
                return self.batch.find(word)  # dense or highly periodic
            start, end = ends[i-1] if i else 0, ends[i]
            resume = end
            if p + len(suffix) <= end:  # reject hits spanning adjacent tails
                rel = p - shift - start
                if rel < 0:
                    q = -rel
                    if q not in bridges:
                        bridges[q] = word[q:shift] if head.endswith(word[:q]) else None
                    check = bridges[q]
                    if check is not None and text.startswith(check, start):
                        out[i] = len(head) + rel
                    else:
                        resume = p + 1  # another crossing may still work
                else:
                    # All remaining candidates start in this same tail or later.
                    if shift:
                        rel = text.find(word, p-shift, end) - start
                    if rel >= 0:
                        out[i] = len(head) + rel
            p = text.find(suffix, resume)
        return out


class Pages:
    """Strong control. Index only every 16th end, verify each surviving page."""

    def __init__(self, head, tails):
        self.batch = PrefixBatch(head, tails)
        self.text = head[:0].join(self.batch.tails)
        offsets = accumulate(map(len, self.batch.tails))
        self.ends = tuple(islice(offsets, 15, None, 16)) + (len(self.text),)

    def find(self, word):
        h = self.batch.prefix
        if type(word) is not type(h):
            raise TypeError("word and rows must have the same type")
        hit = h.find(word)
        out = [hit] * len(self.batch)
        if hit >= 0:
            return out
        shift = _split(h, word)
        suffix, base = word[shift:], len(h)-shift
        long = shift and len(word) >= 4096
        edge = None if long else h[base:]
        pos = self.text.find(suffix)
        probes = 0
        while pos >= 0:
            page = bisect_right(self.ends, pos)
            probes += 1
            if probes >= 4 and probes * 3 > page:
                return self.batch.find(word)
            block = slice(page*16, (page+1)*16)
            tails = self.batch.tails[block]
            if long:
                found = crossing_search(h, tails, word)
            else:
                found = [base+p if (p := (edge+t).find(word)) >= 0 else -1 for t in tails]
            out[block] = found
            pos = self.text.find(suffix, self.ends[page])
        return out


class Flat:
    """Native baseline for already valid, homogeneous inputs."""

    def __init__(self, head, tails):
        self.rows = [head + t for t in tails]

    def find(self, word):
        return [row.find(word) for row in self.rows]


METHODS = (Flat, PrefixBatch, Pages, Packed)


def check(head, tails, queries):
    oracle = Flat(head, tails)
    indexes = [cls(head, tails) for cls in METHODS[1:]]
    for q in queries:
        expected = oracle.find(q)
        for index in indexes:
            if index.find(q) != expected:
                raise AssertionError((type(index).__name__, q, head, tails))
    return len(tails) * len(queries)


def differential():
    rng = Random(7211)
    count = check(b"aba", [b"", b"a", b"b", b"", b"ab", b"aaba", b"baba"],
                  [b"", b"ab", b"baab", b"aa", b"abab", b"ababab", b"bababa"])
    count += check("aba", ["baaba", "ab", "ba", "", ""] * 7, ["abaaba", "baba"])
    count += check("abcd", ["d!abcd!", "", "!", "ab"] * 5, ["abcd!", "!ab"])
    for alphabet in (b"aab\0\xff", "aab\0é👋界"):
        def word(n):
            return alphabet[:0].join(alphabet[i:i+1] for i in rng.choices(range(len(alphabet)), k=n))
        for _ in range(80):
            head = word(rng.randrange(32))
            tails = [word(rng.randrange(20)) for _ in range(rng.randrange(70))]
            joined = head[:0].join(tails)
            # Plant potential false positives across adjacent packed rows.
            queries = [word(rng.randrange(12)) for _ in range(5)]
            for i in range(min(len(tails)-1, 8)):
                queries += [tails[i][-3:] + tails[i+1][:4], head[-5:] + tails[i][:2]]
            count += check(head, tails, queries + [joined, head[:0]])
    return count


def run_case(name, head, tails, queries):
    checks = check(head, tails, queries)
    print(f"\n{name}   {len(tails)} rows   {len(queries)} queries   {checks} positions")
    print("method          setup_us   cold_us   warm_us")
    runs = {}
    for cls in METHODS:
        ready = cls(head, tails)
        runs[cls, 0] = lambda c=cls: c(head, tails)
        runs[cls, 1] = lambda c=cls: list(map(c(head, tails).find, queries))
        runs[cls, 2] = lambda obj=ready: list(map(obj.find, queries))
    rng = Random(308)
    order = list(runs)
    samples = {k: [] for k in order}
    for f in runs.values():
        f()
    for _ in range(5):
        rng.shuffle(order)
        for key in order:
            call = runs[key]
            repeats = 1 if key[0] is Flat and len(tails) > 256 else 3
            start = perf_counter_ns()
            for _ in range(repeats):
                call()
            samples[key].append((perf_counter_ns()-start) / (1000*repeats))
    for cls in METHODS:
        print(f"{cls.__name__:14s}", *(f"{median(samples[cls,i]):9.2f}" for i in range(3)))


def sweep():
    # Fix row length and query bytes. Vary only header length and hit rate.
    ids = Random(861).sample(range(512), 512)
    for n in (0, 64, 2048):
        head = (b"reserve/pool 17\n" * 128)[:n]
        for hits in (0, 16, 64, 512):
            tails = [f"id={i:03d} ".encode() + (b"flag=keep zone=E day=10" if i < hits
                                             else b"flag=drop zone=W day=11") for i in ids]
            run_case(f"{n} header bytes, {hits} hits each", head, tails,
                     [b"flag=keep", b"zone=E", b"day=10"])


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--sweep", action="store_true", help="vary header length and hit rate")
    print(python_implementation(), python_version(), machine(), "five shuffled rounds")
    if parser.parse_args().sweep:
        return sweep()
    print("Checked", differential(), "additional row positions")
    rng = Random(409)
    head = b"dispatch/parcel manifest v4\n" + b"".join(
        f"depot {i:03d} zone={i%11} cart={i%23}\n".encode() for i in range(96)
    ) + b"scan|"
    ids = rng.sample(range(10**8), 3072)
    tails = [f"{k:08d} depot={k%96:03d} weight={rng.randrange(50,9999)}g\n".encode() for k in ids]
    sample = rng.sample(tails, 12)
    mixed = ([t[:8] for t in sample[:4]] + [b"scan|" + t[:8] for t in sample[4:8]]
             + [t[9:18] for t in sample[8:]] + [t[4:8] for t in sample[:3]] + [b"oversize"])
    run_case("mixed manifest", head, tails, mixed)
    common = [b"depot=", b"weight=", b"g\n", b"=0"]
    run_case("frequent fields", head, tails, common)
    run_case("short header", b"v4|", tails[:192], common)

    # Padded binary metadata, variable alignment, eight exceptional flag codes.
    codes = list(range(224, 232)) + [1] * (1024-8)
    rng.shuffle(codes)
    frames = [bytes(i % 17) + bytes([c]) + tails[i] for i, c in enumerate(codes)]
    run_case("padded flags", b"parcel-v4" + bytes(4096), frames,
             [bytes(4095) + bytes([c]) for c in range(224, 232)])


if __name__ == "__main__":
    main()
