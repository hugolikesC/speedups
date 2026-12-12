"""Count exact token phrases on a fixed source snapshot, with optional BM25 checks."""

import argparse
from array import array
from bisect import bisect_left
from collections import Counter
from functools import partial
from hashlib import sha256
from heapq import nlargest
import io
import json
from operator import itemgetter
from pathlib import Path
from random import Random
import re
from statistics import median
from subprocess import check_output
import tarfile
from time import process_time_ns

REV = "e28835cc2b0d0aa1d36b77d0e83bac28f60967a6"
CORPUS = "236288c4da4759160c678601d976be6b9d87c9b9cc42b808a17e8b9cdc22f662"
WORD = re.compile(rb"\w+")
ALPHABET = b"0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_"
TABLE = bytes(i if i in ALPHABET else 32 for i in range(256))
GROUPS = {
    "common": ("if not", "for i", "self data", "in range", "is None", "return self"),
    "specific": ("import argparse", "json dumps", "zlib compress", "math log1p",
                 "hashlib sha256", "from functools"),
    "longer": ("from collections import", "from pathlib import Path", "for i in range",
               "is not None", "def __init__ self", "if not isinstance"),
    "symbols": ("perf_counter_ns", "bisect_left", "sha256", "memoryview", "argparse", "tempfile"),
}


def sources(path=None):
    """Read a .py-only git archive as data. No files are extracted to disk."""
    archive = path.open("rb") if path else io.BytesIO(check_output(
        ["git", "-C", "../..", "archive", "--format=tar", REV, "--", "*.py"]))
    digest, files = sha256(), []
    with archive, tarfile.open(fileobj=archive, mode="r:") as tar:
        for entry in sorted(tar, key=lambda e: e.name):
            if entry.isdir():
                continue
            if not (entry.isreg() and entry.name.endswith(".py") and
                    len(files) < 387 and 0 < entry.size <= 36786):
                raise ValueError("unexpected archive member")
            with tar.extractfile(entry) as stream:
                data = stream.read()
            for field in (entry.name.encode(), data):
                digest.update(len(field).to_bytes(8, "big"))
                digest.update(field)
            files.append(data)
    if digest.hexdigest() != CORPUS:
        raise ValueError("expected the Python sources from " + REV)
    return tuple(files)


def validate(q):
    if (type(q) is not tuple or not 1 <= len(q) <= 4 or
            not all(type(w) is bytes and WORD.fullmatch(w) for w in q)):
        raise ValueError("expected a tuple of one to four ASCII words as bytes")


def tokens(data):
    return data.translate(TABLE).split()


def scan(files, q, gate=False):
    """Consume only the first literal so overlapping phrases still match."""
    validate(q)
    first = q[0]
    # A literal prefix allows fast skipping. Test its left edge after the match.
    pattern = first + rb"(?<!\w" + first + rb")"
    pattern += rb"(?=\W+" + rb"\W+".join(q[1:]) + rb"\b)" if q[1:] else rb"\b"
    matches = re.compile(pattern).findall
    if gate:
        longest = max(q, key=len)
        return sum(len(matches(data)) for data in files if longest in data)
    return sum(len(matches(data)) for data in files)


class Positions:
    """Search at the least frequent word, optionally promoting common words."""
    def __init__(self, files, *, masks=False):
        self.words = {}
        tape = array("I")
        for data in files:
            for word in tokens(data):
                entry = self.words.get(word)
                if entry is None:
                    entry = self.words[word] = [len(self.words) + 1, array("I"), 0]
                entry[1].append(len(tape))
                tape.append(entry[0])
            tape.append(0)  # file boundary
        self.tape, self.width = tape.tobytes(), tape.itemsize
        if masks:
            for entry in self.words.values():
                positions = entry[1]
                if len(positions) >= 512:
                    bits = bytearray(1 + positions[-1] // 8)
                    for p in positions:
                        bits[p >> 3] |= 1 << (p & 7)
                    entry[2] = int.from_bytes(bits, "little")

    def count(self, q):
        validate(q)
        try:
            entries = [self.words[w] for w in q]
        except KeyError:
            return 0
        if len(q) == 1:
            return len(entries[0][1])
        if all(e[2] for e in entries):
            starts = entries[0][2]
            for i, e in enumerate(entries[1:], 1):
                starts &= e[2] >> i
            return starts.bit_count()
        anchor = min(range(len(q)), key=lambda i: len(entries[i][1]))
        needle = array("I", (e[0] for e in entries)).tobytes()
        match = self.tape.startswith
        return sum(p >= anchor and match(needle, (p - anchor) * self.width)
                   for p in entries[anchor][1])


class SuffixIndex:
    """Count phrases using the sorted next three token IDs for each first word."""
    def __init__(self, files):
        words = {}
        for data in files:
            following = 0
            for word in reversed(tokens(data)):
                row = words.get(word)
                if row is None:
                    if len(words) == (1 << 21) - 1:
                        raise ValueError("vocabulary exceeds 21-bit token IDs")
                    row = words[word] = ((len(words) + 1) << 42, [])
                row[1].append(following)
                following = row[0] | (following >> 21)
        for word, (code, values) in words.items():
            values.sort()
            words[word] = code, array("Q", values)
        self.words = words

    def count(self, q):
        validate(q)
        prefix = 0
        try:
            bucket = self.words[q[0]][1]
            if len(q) == 1:
                return len(bucket)
            for word in reversed(q[1:]):
                prefix = self.words[word][0] | (prefix >> 21)
        except KeyError:
            return 0
        lo = bisect_left(bucket, prefix)
        stop = prefix + (1 << (21 * (4 - len(q))))
        return bisect_left(bucket, stop, lo) - lo


def phrase(text):
    return tuple(text.encode("ascii").split())


def bigrams(files):
    """Specialized control for two-word requests only."""
    freq = Counter()
    for data in files:
        words = tokens(data)
        freq.update(zip(words, words[1:]))

    def count(q):
        validate(q)
        if len(q) != 2:
            raise ValueError("expected two words")
        return freq[q]

    return count


def selected(files, queries, tokenize=tokens):
    """One corpus pass when all requests are known. Only keep requested keys."""
    phrases = list(map(phrase, queries))
    groups = {}
    for q in phrases:
        validate(q)
        groups.setdefault(len(q), set()).add(q)
    counts = Counter()
    for data in files:
        words = tokenize(data)
        for n, wanted in groups.items():
            windows = zip(*(words[i:] for i in range(n)))
            counts.update(filter(wanted.__contains__, windows))
    return [counts[q] for q in phrases]


def excerpts(files):
    """A second workload drawn from the source without a frequency filter."""
    seen = {}
    for data in files:
        words = WORD.findall(data)
        for i in range(0, len(words) - 3, 97):
            for n in range(1, 5):
                seen[b" ".join(words[i:i + n]).decode("ascii")] = None
    return tuple(seen)


def signature(results):
    if type(results[0]) is int:
        return results
    return [[(doc, score.hex()) for doc, score in row] for row in results]


def measure(methods, queries, expected, *, fresh=False, loops=4):
    """Fresh samples include a full construction. Warm samples reuse the index."""
    order, rng = list(methods), Random(74)
    samples = {name: [] for name in order}
    truth = signature(expected)
    for trial in range(6):
        rng.shuffle(order)
        for name in order:
            repeat = 1 if fresh or name in ("scan", "gate") else loops
            start = process_time_ns()
            call = methods[name]() if fresh else methods[name]
            ready = process_time_ns()
            for _ in range(repeat):
                got = call(queries)
            finish = process_time_ns()
            del call
            released = process_time_ns()
            if signature(got) != truth:
                raise AssertionError((name, queries))
            del got
            if trial:
                if fresh:
                    value = [round((t - start) / 1e6, 4) for t in (ready, finish, released)]
                else:
                    value = round((finish - ready) / (1000 * repeat * len(queries)), 4)
                samples[name].append(value)
    return samples


def phrase_trials(files, bulk):
    def run(count):
        return lambda queries: [count(phrase(q)) for q in queries]

    build = {
        "scan": lambda: run(partial(scan, files)),
        "gate": lambda: run(partial(scan, files, gate=True)),
        "positions": lambda: run(Positions(files).count),
        "masks": lambda: run(Positions(files, masks=True).count),
        "suffix": lambda: run(SuffixIndex(files).count),
        "pairs": lambda: run(bigrams(files)),
    }
    pairs = GROUPS["common"] + GROUPS["specific"]
    # Probe overlapping occurrences and missing words as well.
    extra = ("0 0", "0 0 0", "x x x x", "self self", "word_absent_30478")
    queries = sum(GROUPS.values(), ()) + extra
    truth = dict(zip(queries, selected(files, queries, WORD.findall), strict=True))
    cold = {**build, "selected": lambda: partial(selected, files)}
    result = {"counts": truth, "fresh_ms": measure(cold, pairs, [truth[q] for q in pairs],
                                                  fresh=True)}
    if bulk:
        mixed = excerpts(files)
        target = selected(files, mixed, WORD.findall)
        control = {k: cold[k] for k in ("selected", "masks", "suffix")}
        result["bulk_queries"] = len(mixed)
        result["bulk_digest"] = sha256(repr(target).encode()).hexdigest()
        result["bulk_ms"] = measure(control, mixed, target, fresh=True)
    available = {name: make() for name, make in build.items()}
    warm = {}
    for label, qs in [*GROUPS.items(), ("extra", extra)]:
        methods = {k: f for k, f in available.items()
                   if k != "pairs" or label in ("common", "specific")}
        if label == "extra":
            for f in methods.values():
                if f(qs) != [truth[q] for q in qs]:
                    raise AssertionError("extra phrase probe")
        else:
            warm[label] = measure(methods, qs, [truth[q] for q in qs], loops=16)
    result["warm_us"] = warm
    return result


def dense(index, query, k):
    """Accumulate posted impacts into a fresh vector. Stable ties use file order."""
    scores = [0.0] * index.n
    for term in index.terms(query):
        p = index.postings[term]
        for doc, value in zip(p.ids, p.impacts):
            scores[doc] += value
    return nlargest(k, enumerate(scores), key=itemgetter(1))


def rank_trials(files):
    if __package__:
        from .challenge import MaskIndex
        from .oracle import BruteBM25
        from .sparse import SparseBM25, search_batch
    else:
        from challenge import MaskIndex
        from oracle import BruteBM25
        from sparse import SparseBM25, search_batch

    docs = [data.decode("utf-8") for data in files]
    queries = sum(GROUPS.values(), ())

    def batch(search, k=5):
        return lambda qs: [search(q, k) for q in qs]

    build = {
        "full": lambda: batch(BruteBM25(docs).search),
        "adaptive": lambda: batch(SparseBM25(docs).search),
        "mask_layer": lambda: batch(MaskIndex(SparseBM25(docs)).search),
        "known": lambda: partial(search_batch, docs),
    }
    fresh = measure(build, queries, build["full"]()(queries), fresh=True)
    full, index = BruteBM25(docs), SparseBM25(docs)
    masks = MaskIndex(index)
    searches = {"full": full.search, "postings": index.search_unpruned,
                "dense": partial(dense, index), "adaptive": index.search,
                "mask_layer": masks.search}
    warm, plans, digests = {}, {}, {}
    for k in (5, 6, 7, 20):
        methods = {name: batch(search, k) for name, search in searches.items()}
        expected = methods["full"](queries)
        warm[str(k)] = measure(methods, queries, expected)
        plans[str(k)] = dict(Counter(index.explain(q, k)[1].plan for q in queries))
        digests[str(k)] = sha256(repr(signature(expected)).encode()).hexdigest()
    return {"fresh_ms": fresh, "warm_us": warm, "plans": plans, "digests": digests}


def display(section):
    print("Setup / through first batch / through release, median CPU ms")
    for group in ("fresh_ms", "bulk_ms"):
        if group in section:
            if group == "bulk_ms":
                print("Distinct source phrases", section["bulk_queries"])
            for name, samples in section[group].items():
                print(f"{name:12}", *(f"{median(col):10.3f}" for col in zip(*samples)))
    print("Warm median CPU microseconds per query")
    for label, methods in section["warm_us"].items():
        print(label, " ".join(f"{key}={median(v):.3f}" for key, v in methods.items()))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--archive", type=Path, help="previously exported .py-only git tar archive")
    cli.add_argument("--bulk", action="store_true", help="also sample phrases across all files")
    cli.add_argument("--rank", action="store_true", help="also test the local BM25 lab")
    cli.add_argument("--json", action="store_true", help="include every measured round")
    args = cli.parse_args()
    files = sources(args.archive)
    report = {"commit": REV, "corpus_sha256": CORPUS, "files": len(files),
              "bytes": sum(map(len, files)), "groups": GROUPS,
              "phrases": phrase_trials(files, args.bulk)}
    if args.rank:
        report["ranking"] = rank_trials(files)
    if args.json:
        print(json.dumps(report, indent=2, allow_nan=False))
    else:
        print("First batch includes both sets of six two-word queries")
        display(report["phrases"])
        if args.rank:
            print("BM25, first batch includes all 24 queries at k=5")
            display(report["ranking"])
            print("Adaptive plans", report["ranking"]["plans"])


if __name__ == "__main__":
    main()
