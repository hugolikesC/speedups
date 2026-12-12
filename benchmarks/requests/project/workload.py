"""Offline package review, opaque questions and application-specific controls."""
from __future__ import annotations

import json
from pathlib import Path
from random import Random
from struct import Struct

# Numeric module IDs follow the public package inventory in check.py.
GROUPS = ((0, 1, 6, 12, 13), (2, 3, 4, 11), (7, 8, 10), (5, 9))
N, G, SLOTS = 14, len(GROUPS), 5
API, PRIOR, HITS, CASES, ASSERTS = range(SLOTS)
VIEW, NEED = SLOTS * N, SLOTS * N + 1
REC = Struct("<HHBHH")  # symbol, declaration shape, flags, line span, branch sites
HIT = Struct("<HH")     # symbol, test case (unique pair)
METHOD, ROOT, DOC = 1, 2, 4
ALL, TOP, PACKAGE, METHODS = range(4)
# Four helper answers per module, then thirteen additive statistics.
LIVE, BASE, DIFF, THIN = range(4)
H = 4
(SYMBOLS, ADDED, MODIFIED, REMOVED, UNDOC, WEAK, RECENT, TESTS,
 ASSERTIONS, MENTIONS, LINES, DECISIONS, AFFECTED) = range(13)
K = 13
DETAIL = (WEAK, RECENT, TESTS, UNDOC, ADDED, MODIFIED, DECISIONS)
M, D = H + K, K + 1 + len(DETAIL)
COUNT = M * N + D * (G + 1)
FIXTURE = Path(__file__).with_name("fixture.json")


def _filter(raw, view):
    if view == ALL:
        return raw
    bits = ROOT if view == PACKAGE else METHOD
    take = 0 if view == TOP else bits
    return b"".join(raw[i:i+REC.size] for i in range(0, len(raw), REC.size)
                    if raw[i+4] & bits == take)


def compute(q, read, ask):
    """Only consult current slots and lower-numbered questions."""
    if q >= N * M:
        g, metric = divmod(q - N * M, D)
        start = q - metric
        if metric < K:
            if g == G:
                return sum(ask(N * M + i * D + metric) for i in range(G))
            return sum(ask(i * M + H + metric) for i in GROUPS[g])
        if metric == K:
            best, score = None, 0
            if g < G:
                candidates = GROUPS[g]
            else:
                candidates = (ask(N * M + i * D + K) for i in range(G))
            for i in candidates:
                if i is not None:
                    n = ask(i * M + H + WEAK)
                    if n > score or (best is not None and n == score and i < best):
                        best, score = i, n
            return best
        winner = ask(start + K)
        if winner is None:
            return None
        return ask(winner * M + H + DETAIL[metric - K - 1])

    i, col = divmod(q, M)
    slot, start = i * SLOTS, q - col
    if col in (LIVE, BASE):
        raw = read(slot + col)
        return _filter(raw, read(VIEW)) if raw else b""
    if col == DIFF:
        current = ask(start + LIVE)
        if not current:
            return b""
        old = {row[0]: row for row in REC.iter_unpack(ask(start + BASE))}
        return bytes(1 if row[0] not in old else 2 if row != old[row[0]] else 0
                     for row in REC.iter_unpack(current))
    if col == THIN:
        current = ask(start + LIVE)
        if not current:
            return b""
        need = read(NEED)
        hits = {}
        for symbol, test in HIT.iter_unpack(read(slot + HITS)):
            hits[symbol] = hits.get(symbol, 0) + 1
        return bytes(int(hits.get(row[0], 0) < need) for row in REC.iter_unpack(current))

    metric = col - H
    stat = start + H
    if metric == SYMBOLS:
        return len(ask(start + LIVE)) // REC.size
    if metric in (ADDED, MODIFIED):
        return ask(start + DIFF).count(bytes((metric,)))
    if metric == REMOVED:
        old = len(ask(start + BASE)) // REC.size
        return old + ask(stat + ADDED) - ask(stat + SYMBOLS) if old else 0
    if metric == UNDOC:
        return sum(not row[2] & DOC for row in REC.iter_unpack(ask(start + LIVE)))
    if metric == WEAK:
        return sum(ask(start + THIN))
    if metric == RECENT:
        flags = ask(start + DIFF)
        if not any(flags):
            return 0
        return sum(missing for change, missing in zip(flags, ask(start + THIN)) if change)
    if metric == TESTS:
        return read(slot + CASES) if ask(stat + SYMBOLS) else 0
    if metric == ASSERTIONS:
        return read(slot + ASSERTS) if ask(stat + TESTS) else 0
    if metric == MENTIONS:
        if not ask(stat + TESTS):
            return 0
        selected = {s for s, *_ in REC.iter_unpack(ask(start + LIVE))}
        return len({t for s, t in HIT.iter_unpack(read(slot + HITS)) if s in selected})
    if metric in (LINES, DECISIONS):
        field = 3 if metric == LINES else 4
        return sum(row[field] for row in REC.iter_unpack(ask(start + LIVE)))
    return int(any(ask(stat + k) for k in (ADDED, MODIFIED, REMOVED)))


def _snapshot(rows):
    for current, previous, mentions, tests, assertions in rows:
        yield bytes.fromhex(current) if current is not None else None
        yield bytes.fromhex(previous) if previous is not None else None
        yield bytes.fromhex(mentions)
        yield tests
        yield assertions


def cases(seed):
    """One warm audience and one rotating audience on the same source history."""
    revisions = json.loads(FIXTURE.read_bytes())["revisions"]
    result = {}
    for title, switching in (("project-release", False), ("project-review", True)):
        rng = Random(seed)
        frames = []
        previous = None
        for revision in revisions:
            slots = tuple(_snapshot(revision["modules"]))
            offset = int(rng.random() * G)
            policies = ((ALL, 1), (TOP, 1), (PACKAGE, 2), (METHODS, 1), (ALL, 2))
            for page in range(5):
                now = slots + policies[page if switching else 0]
                if previous is None:
                    initial = previous = now
                edits = {i: b for i, (a, b) in enumerate(zip(previous, now))
                         if type(a) is not type(b) or a != b}
                previous = now
                global_q = N * M + G * D
                # The landing page shows category cards and a project summary.
                if page == 0 or switching:
                    requested = list(range(global_q, COUNT))
                    for g in range(G):
                        requested += [N * M + g * D + k for k in
                                      (SYMBOLS, ADDED, REMOVED, WEAK, RECENT, MENTIONS, K)]
                else:
                    requested = [global_q + k for k in (SYMBOLS, WEAK, AFFECTED, K)]
                # Four section pages. Keep duplicate heading and footer requests.
                if page:
                    g = (offset + page - 1) % G
                    group = N * M + g * D
                    requested += list(range(group, group + D))
                    for i in GROUPS[g]:
                        requested += [i * M + H + k for k in
                                      (SYMBOLS, ADDED, MODIFIED, REMOVED, WEAK,
                                       RECENT, TESTS, MENTIONS, DECISIONS)]
                requested += [global_q, global_q + WEAK]
                frames.append((edits, tuple(requested)))
        result[title] = (initial, COUNT, compute, frames)
    return result


# The two controls know the entire calculation and can fuse module statistics.
# They never call the opaque function or receive any future edits.
def _module(x, i):
    now, old, evidence, tests, assertions = x[i*SLOTS:(i+1)*SLOTS]
    view, threshold = x[VIEW], x[NEED]

    def selected(data):
        if not data:
            return {}
        return {s: (shape, flags, lines, branches)
                for s, shape, flags, lines, branches in REC.iter_unpack(data)
                if (view == ALL or (view == TOP and not flags & METHOD)
                    or (view == PACKAGE and flags & ROOT)
                    or (view == METHODS and flags & METHOD))}

    a, b = selected(now), selected(old)
    tally = dict.fromkeys(a, 0)
    touched = set()
    if a:
        for s, t in HIT.iter_unpack(evidence):
            if s in tally:
                tally[s] += 1
                touched.add(t)
    else:
        tests = assertions = 0
    missing = bytearray()
    changed = bytearray()
    undoc = recent = span = splits = 0
    for s, (sig, flags, lines, branches) in a.items():
        delta = 1 if s not in b else 2 if a[s] != b[s] else 0
        low = tally[s] < threshold
        changed.append(delta)
        missing.append(low)
        recent += low and delta != 0
        undoc += not flags & DOC
        span += lines
        splits += branches
    removed = len(b.keys() - a.keys())
    if view == ALL:
        live, base = now or b"", old or b""
    else:
        live, base = (b"".join(REC.pack(s, *row) for s, row in data.items())
                      for data in (a, b))
    return (live, base, bytes(changed), bytes(missing), len(a), changed.count(1),
            changed.count(2), removed, undoc, sum(missing), recent, tests,
            assertions, len(touched), span, splits, int(bool(removed or any(changed))))


class _Review:
    def __init__(self, initial, incremental):
        self.x = list(initial)
        self.incremental = incremental
        self.tables = {}

    def apply(self, edits, requests):
        changed = set()
        for index, value in edits.items():
            self.x[index] = value
            if index < VIEW:
                changed.add(index // SLOTS)
        if self.incremental and changed:
            # Discard stale per-module data for all known audiences, including
            # any audience that is not being requested on this page.
            for cells, invalid in self.tables.values():
                for i in changed:
                    cells[i*M:(i+1)*M] = [None] * M
                invalid.update(changed)
        if not requests:
            return ()
        key = (self.x[VIEW], self.x[NEED]) if self.incremental else None
        if key not in self.tables:
            self.tables[key] = ([None] * COUNT, set(range(N)))
        a, dirty = self.tables[key]
        if not self.incremental:
            dirty.update(range(N))
        if dirty:
            for i in dirty:
                a[i*M:(i+1)*M] = _module(self.x, i)
            for g, members in enumerate((*GROUPS, range(N))):
                if dirty.isdisjoint(members):
                    continue
                start = N*M + D*g
                cols = [a[i*M+H:(i+1)*M] for i in members]
                a[start:start+K] = map(sum, zip(*cols))
                # Group IDs are ascending, so the first maximum wins ties.
                winner = max(members, key=lambda i: a[i*M+H+WEAK])
                if a[winner*M+H+WEAK] == 0:
                    winner = None
                a[start+K] = winner
                for j, k in enumerate(DETAIL, start+K+1):
                    a[j] = a[winner*M+H+k] if winner is not None else None
            dirty.clear()
        return tuple(map(a.__getitem__, requests))


def direct(initial, count, compute):
    """Tailored full recomputation using the known package review schema."""
    return _Review(initial, False)


def edited(initial, count, compute):
    """Maintain the current modules for each of at most eight audience policies."""
    return _Review(initial, True)


def expected(sample):
    """Compute every answer from scratch per page, independently of compute."""
    initial, count, fn, frames = sample
    reader = direct(initial, count, fn)
    return [reader.apply(edits, requests) for edits, requests in frames]
