"""Complete source snapshots, two exact reductions and two live rankings."""

from collections import Counter
from hashlib import sha256
from heapq import nlargest
import json
from operator import add
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from speedups.ranking import TopK
from speedups.revisions import SnapshotReducer

FIXTURE = "../../splices/project/history.jsonl"
PIN = "f23f5d56bdc229297d3d842d4b306e3a0088b73ba7d3797e28def1f7bb667b8a"
K, HEIGHT = 8, 128
WORDS = b"if elif else for while try except raise return def class with and or".split()
WORD_INDEX = {w: i for i, w in enumerate(WORDS)}
KEYWORD = re.compile(rb"\b(?:" + b"|".join(WORDS) + rb")\b")
NAME = re.compile(rb"\b[A-Za-z_]\w*\b")
HEAD, TAIL = re.compile(rb"\w*"), re.compile(rb"\w*\Z")
CAP = max(map(len, WORDS)) + 1
MAIN = ("Direct", "Builtin", "Package")
DISCOVERY = ("Scores", "Changes")


def need(ok, why):
    if not ok:
        raise ValueError(why)


def snapshots():
    """Extract just tools/verify.py. Never execute or print the historical text."""
    raw = (HERE / FIXTURE).read_bytes()
    need(sha256(raw).hexdigest() == PIN, "changed source fixture")
    documents = []
    for line in raw.splitlines():
        if not line.startswith(b'["tools/verify.py",'):
            continue
        _, _, digest, *edit = json.loads(line)
        piece = edit[-1].encode("utf-8")
        if documents:
            start, end, _ = edit
            old = documents[-1]
            need(0 <= start <= end <= len(old), "source edit bounds")
            piece = old[:start] + piece + old[end:]
            need(piece != old, "unchanged content")
        else:
            need(len(edit) == 1, "missing original")
        need(sha256(piece).hexdigest() == digest, "source revision mismatch")
        documents.append(piece)
    need(len(documents) == 58 and sum(map(len, documents)) == 555097, "snapshot inventory")
    return tuple(documents)


def census(raw):
    counts = Counter(KEYWORD.findall(raw))
    return tuple(counts[w] for w in WORDS)


def scan(raw):
    head = HEAD.match(raw, 0, CAP)[0]
    tail = TAIL.search(raw[-CAP:])[0]
    return census(raw), head, tail, len(head) == len(raw)


def merge(a, b):
    left, head, end, short_left = a
    right, start, tail, short_right = b
    counts = list(map(add, left, right))
    if end and start:
        # Two adjacent partial words turn into exactly one maximal word.
        for word, sign in ((end, -1), (start, -1), (end + start, 1)):
            i = WORD_INDEX.get(word)
            if i is not None:
                counts[i] += sign
    joined = short_left and short_right and len(head) + len(start) <= CAP
    if short_left:
        head = (head + start)[:CAP]
    if short_right:
        tail = (end + tail)[-CAP:]
    return tuple(counts), head, tail, joined


def linefeeds(raw):
    return raw.count(b"\n")


def reduce_stream(kind, method, items):
    lines = kind == "linefeeds"
    if method == "Package":
        reducer = SnapshotReducer(linefeeds, add) if lines else SnapshotReducer(scan, merge)
        for raw in items:
            value = reducer.apply(raw)
            yield value if lines else value[0]
    elif method == "Direct":
        yield from map(linefeeds if lines else census, items)
    elif lines:
        for raw in items:
            yield len(raw.split(b"\n")) - 1
    else:
        for raw in items:
            hits = KEYWORD.findall(raw)
            yield tuple(hits.count(w) for w in WORDS)


def widths(raw):
    lines = raw.split(b"\n", HEIGHT)
    values = tuple(map(len, lines[:HEIGHT]))
    return values + (-1,) * (HEIGHT - len(values))


def scores(kind, items):
    if kind == "rows":
        yield from map(widths, items)
        return
    first = Counter(NAME.findall(next(items)))
    vocabulary = tuple(sorted(first))
    yield tuple(map(first.__getitem__, vocabulary))
    for raw in items:
        counts = Counter(NAME.findall(raw))
        yield tuple(map(counts.__getitem__, vocabulary))


def changes(vectors):
    previous = next(vectors)
    yield previous
    for current in vectors:
        yield tuple((i, b) for i, (a, b) in enumerate(zip(previous, current, strict=True)) if a != b)
        previous = current


def leaders(board, method):
    ids = range(len(board))
    if method == "Direct":
        return tuple(sorted(ids, key=board.__getitem__, reverse=True)[:K])
    return tuple(nlargest(K, ids, key=board.__getitem__))


def rank_stream(method, items, complete):
    if method == "Package":
        stream = changes(items) if complete else items
        ranking = TopK(next(stream), K)
        yield ranking.apply(())
        for update in stream:
            yield ranking.apply(update)
        return

    if complete:
        previous = None
        for current in items:
            if current != previous:
                answer = leaders(current, method)
            previous = current
            yield answer
    else:
        board = list(next(items))
        answer = leaders(board, method)
        yield answer
        for update in items:
            if update:
                for i, score in update:
                    board[i] = score
                answer = leaders(board, method)
            yield answer


def run(job, method, payload):
    """Consume complete versions or supplied batches, one revision at a time."""
    items = iter(payload)
    if job in ("linefeeds", "keywords"):
        return reduce_stream(job, method, items)
    kind, mode = job.split("/")
    if mode == "supplied":
        return rank_stream(method, items, False)
    stream = scores(kind, items)
    if mode == "discovery":
        return changes(stream) if method == "Changes" else stream
    return rank_stream(method, stream, True)


def reference(documents):
    """Independent scanners and ordered pairs. All ranks are from current scores."""
    feeds, words, tokens, rows = [], [], [], []
    for raw in documents:
        feeds.append(sum(c == 10 for c in raw))
        freq = {}
        for word in re.split(rb"[^a-zA-Z_0-9]+", raw):
            if word and not 48 <= word[0] <= 57:
                freq[word] = freq.get(word, 0) + 1
        words.append(tuple(freq.get(w, 0) for w in WORDS))
        if not tokens:
            ids = sorted(freq)
        tokens.append(tuple(freq.get(w, 0) for w in ids))
        positions = [-1] + [i for i, c in enumerate(raw) if c == 10] + [len(raw)]
        row = [b-a-1 for a, b in zip(positions, positions[1:])]
        rows.append(tuple((row + [-1]*HEIGHT)[:HEIGHT]))

    cases = {"linefeeds": (documents, dict.fromkeys(MAIN, feeds)),
             "keywords": (documents, dict.fromkeys(MAIN, words))}
    for kind, vectors in (("vocabulary", tokens), ("rows", rows)):
        n = len(vectors[0])
        need(n >= K, "too few ranking slots")
        replies = [tuple(i for _, i in sorted((-v, i) for i, v in enumerate(board))[:K])
                   for board in vectors]
        batches = [vectors[0]]
        for earlier, now in zip(vectors, vectors[1:]):
            batches.append(tuple((i, now[i]) for i in range(n) if now[i] != earlier[i]))
        cases[kind + "/complete"] = documents, dict.fromkeys(MAIN, replies)
        cases[kind + "/supplied"] = tuple(batches), dict.fromkeys(MAIN, replies)
        cases[kind + "/discovery"] = documents, dict(Scores=vectors, Changes=batches)
    return cases
