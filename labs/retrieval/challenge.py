"""Exact impact masks for a short catalogue search. Run python3 -B challenge.py."""

import argparse
import math
import operator
import random
import re
import statistics
import time
from collections import Counter, namedtuple
from itertools import product

if __package__:
    from .sparse import SparseBM25, search_batch
else:
    from sparse import SparseBM25, search_batch


Column = namedtuple("Column", "peak absent levels")


def column(posting, n):
    """Keep up to four distinct positive binary64 impacts, plus absence."""
    if len(posting.ids) * 16 < n:
        return None
    by_score = {}
    for doc, weight in zip(posting.ids, posting.impacts):
        if weight not in by_score:
            if len(by_score) == 4:
                present = bytearray((n + 7) // 8)
                for d in posting.ids:
                    i = n - d - 1
                    present[i >> 3] |= 1 << (i & 7)
                bits = int.from_bytes(present, "little")
                # Many weights. Retain only the peak and the absent IDs.
                return Column(max(posting.impacts), (1 << n) - 1 - bits, [])
            by_score[weight] = bytearray((n + 7) // 8)
        bit = n - doc - 1
        by_score[weight][bit >> 3] |= 1 << (bit & 7)
    col = [(w, int.from_bytes(buf, "little")) for w, buf in by_score.items()]
    col.sort(reverse=True)
    # The masks are disjoint. Subtract their union to find all missing IDs.
    col.append((0.0, (1 << n) - 1 - sum(bits for _, bits in col)))
    return Column(col[0][0], col[-1][1], col)


def take(n, bits, score, k):
    while bits and k:
        end = bits.bit_length()
        yield n - end, score  # the highest set bit is the smallest ID
        bits ^= 1 << (end - 1)
        k -= 1


class MaskIndex:
    """Layer an optional accelerator on an immutable in-memory SparseBM25."""

    def __init__(self, base):
        self.base = base
        self.columns = {word: c for word, p in base.postings.items()
                        if (c := column(p, base.n))}
        self.all_ids = (1 << base.n) - 1

    def search(self, query, k=5):
        return self.explain(query, k)[0]

    def explain(self, query, k=5):
        k = operator.index(k)
        # Bypass expensive planning for a literal rare first word.
        first = query.partition(" ")[0] if type(query) is str else ""
        if (not 1 <= k <= 32 or len(self.columns) < 2 or
                (first in self.base.postings and first not in self.columns)):
            return self.base.search(query, k), "fallback"
        words = self.base.terms(query)
        if not 2 <= len(words) <= 5 or any(w not in self.columns for w in words):
            return self.base.search(query, k), "fallback"
        cols = [self.columns[w] for w in words]
        precise = all(c.levels for c in cols)
        if precise:
            # Bound all paths that depart at least once from the peak impacts.
            bits, best, other = self.all_ids, 0.0, -math.inf
            for c in cols:
                bits &= c.levels[0][1]
                other = max(other + c.peak, best + c.levels[1][0])
                best += c.peak
            if bits.bit_count() >= k and best > other:
                return list(take(self.base.n, bits, best, k)), "peaks"

        elif len(cols) == 2 and cols[0].absent == cols[1].absent:
            # Equal supports and identical impacts. Finite doubling is exact.
            a, b = (self.base.postings[w] for w in words)
            if (k <= len(a.head) and math.isfinite(2 * a.head[0][1])
                    and a.impacts == b.impacts):
                return [(d, v + v) for d, v in a.head[:k]], "twins"

        # Bound anything missing a word. All additions follow scoring order.
        full, low, high, missing = self.all_ids, 0.0, 0.0, -math.inf
        for c in cols:
            full &= self.all_ids ^ c.absent
            if precise:
                low += c.levels[-2][0]
            missing = max(missing + c.peak, high)
            high += c.peak
        if not precise:
            if k <= full.bit_count() <= 96:
                lookups = [self.base.postings[w].lookup for w in words]
                scores = []
                for doc, score in take(self.base.n, full, 0.0, 96):
                    for lookup in lookups:
                        score += lookup(doc)
                    scores.append((doc, score))
                scores.sort(key=lambda pair: -pair[1])  # stable in ID order
                if scores[k - 1][1] > missing:
                    return scores[:k], "overlap"
            return self.base.search(query, k), "fallback"

        complete = full.bit_count() >= k and low > missing
        groups = {0.0: full if complete else self.all_ids}
        for col in cols:
            following = {}
            for total, ids in groups.items():
                for value, mask in col.levels:
                    if hits := ids & mask:
                        score = total + value
                        if score in following:
                            following[score] |= hits
                        elif len(following) == 64:
                            return self.base.search(query, k), "fallback"
                        else:
                            following[score] = hits
            groups = following
        result = []
        for score in sorted(groups, reverse=True):
            result.extend(take(self.base.n, groups[score], score, k - len(result)))
            if len(result) == k:
                break
        return result, "complete" if complete else "partition"


def cases(transfer=False):
    rng = random.Random(831)
    fields = [s.split() for s in (
        "shirt jacket sweater dress vest trousers", "linen cotton wool denim",
        "navy sand grey green black", "xs small medium large xl",
        "new good vintage", "north south west central")]
    docs = []
    for i in range(4096):
        row = [f"item{i}"] + [rng.choice(f) for f in fields]
        docs.append(" ".join(row) + rng.choice(["", "", " clearance", " store pickup"]))
    queries = [" ".join(rng.choice(f) for f in rng.sample(fields, length))
               for length in (2, 3, 4) for _ in range(12)]
    queries += ["green black shirt", "xs large wool", "linen denim north", "new good west"]
    rng.shuffle(queries)
    yield "catalogue", docs, queries
    codes = [f"item{i} {rng.choice(fields[-1])}"
             for i in rng.sample(range(len(docs)), len(queries))]
    codes[::2] = [" ".join(reversed(q.split())) for q in codes[::2]]
    yield "identifier", docs, codes
    notes = ("", "Unworn.", "Tag intact.", "Fits as marked.", "Tiny spot on fabric.",
             "Return accepted within seven days.", "Some fading near the lower seam.")
    yield "notes", [row + " " + rng.choice(notes) for row in docs], queries
    if transfer:
        if __package__:
            from .data import natural, workload
        else:
            from data import natural, workload
        for label, generate in [("notices", natural), ("skewed", workload)]:
            docs, batches = generate(4096, seed=1729, per_group=12)
            yield label, docs, [q for group in batches.values() for q in group]


def reference(docs, queries, k=5, k1=1.2, b=0.75):
    """Start from raw text, recompute BM25 and sort every document."""
    def words(text):
        return re.findall(r"\w+", text.casefold())

    counts = [Counter(words(doc)) for doc in docs]
    n = len(counts)
    df = Counter(t for row in counts for t in row)
    avg = sum(row.total() for row in counts) / n if df else 1.0
    norms = [k1 * (1.0 - b + b * row.total() / avg) for row in counts]
    idf = {t: math.log1p((n - f + 0.5) / (f + 0.5)) for t, f in df.items()}
    for query in queries:
        terms = sorted(set(words(query)) & df.keys(), key=lambda t: (df[t], t))
        ranked = []
        for doc, row in enumerate(counts):
            score = 0.0
            for t in terms:
                if tf := row[t]:
                    score += idf[t] * (tf * (k1 + 1.0) / (tf + norms[doc]))
            ranked.append((doc, score))
        yield sorted(ranked, key=lambda hit: -hit[1])[:k]


def signature(result):
    return [[(doc, score.hex()) for doc, score in row] for row in result]


def check():
    triples = list(product(range(5), repeat=3))
    random.Random(1).shuffle(triples)
    grid = ["a " * a + "b " * b + "c " * c for a, b, c in triples]
    # In the first fixture only ID 1 has both peaks, but both sums round alike.
    edge = ["a a a", "a b", "b"]
    overlap = ["a " * 6] + ["a " * i + "b" for i in range(1, 5)] + ["b"]
    tests = [(["a b b", "a a b b"], 2**-52), (["a b b c", "a a b c c"], 1.2),
             (edge, 3.0), (edge, math.nextafter(3.0, 0.0)), ([], 1.2),
             (grid[:64], 1.2), (grid[:65], 1.2), (["a b " * i for i in range(7)], 1.2),
             (overlap, 1.5), (overlap, 1.4999999999999996)]
    for docs, k1 in tests:
        index = MaskIndex(SparseBM25(docs, k1=k1, b=0.0))
        queries = ["A b", "c b a a", "a c", "missing", ""]
        for k in [0, 1, 4, 5, 32, 33, len(docs) + 1]:
            if signature(index.search(q, k) for q in queries) != signature(
                    reference(docs, queries, k, k1, 0.0)):
                raise AssertionError((len(docs), k))


def bench(label, docs, queries, library):
    expected = signature(reference(docs, queries))
    builders = {"adaptive": lambda: SparseBM25(docs),
                "masks": lambda: MaskIndex(SparseBM25(docs))}
    if library:
        if __package__:
            from .native import NativeBM25
        else:
            from native import NativeBM25
        builders["native"] = lambda: NativeBM25(SparseBM25(docs), library)
    methods = [*builders, "one-shot"]
    measures = {name: [] for name in methods}
    rng, sampler = random.Random(919), random.Random(812)
    clock = time.perf_counter_ns
    repeat = 5
    for r in range(-1, 5):  # discard warmup, rotate a shuffled order each cycle
        if r <= 0 or r % len(methods) == 0:
            rng.shuffle(methods)
        permutation = sampler.sample(range(len(queries)), len(queries))
        order = [queries[i] for i in permutation]
        for name in methods:
            if name == "one-shot":
                t0 = clock()
                cold = search_batch(docs, queries)
                times = (0, (clock() - t0) / 1e6, 0)
            else:
                t0 = clock()
                engine = builders[name]()
                t1 = clock()
                run = engine.search_many if name == "native" else (
                    lambda qs: [engine.search(q) for q in qs])
                cold = run(queries)
                t2 = clock()
                for _ in range(repeat):
                    warm = run(order)
                t3 = clock()
                times = ((t1 - t0) / 1e6, (t2 - t0) / 1e6,
                         (t3 - t2) / 1e3 / (len(order) * repeat))
                if signature(warm) != [expected[i] for i in permutation]:
                    raise AssertionError((label, name, "warm"))
                if name == "masks" and r == -1:
                    paths = Counter(engine.explain(q)[1] for q in queries)
                    slots = 1 + sum(len(c.levels) or 1 for c in engine.columns.values())
                del warm, run, engine
            if signature(cold) != expected:
                raise AssertionError((label, name, "first"))
            del cold
            if r >= 0:
                measures[name].append(times)
        methods.append(methods.pop(0))
    print(label, len(docs), "docs,", len(queries), "queries,", slots, "masks", dict(paths))
    print("method      setup ms    first incl. setup ms    warm us/query [min, max]")
    for name, samples in measures.items():
        setup, end, warm = map(statistics.median, zip(*samples))
        if name == "one-shot":
            print(f"{name:10}         -    {end:20.3f}                -")
        else:
            values = [s[2] for s in samples]
            print(f"{name:10} {setup:9.3f}    {end:20.3f}    {warm:13.3f}"
                  f" [{min(values):.3f}, {max(values):.3f}]")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native-library", help="optional existing lab library")
    parser.add_argument("--transfer", action="store_true", help="also try both original corpora")
    args = parser.parse_args()
    check()
    for case in cases(args.transfer):
        bench(*case, args.native_library)
    print("Ordered IDs and hexadecimal scores matched the independent full sort.")
