"""Ordered selection under queue polling, with counters instead of clocks."""

from itertools import islice, product
from random import Random


def queue(row):
    return row[0]


class Select:
    """Create one selector per immutable tuple and pure integer/string key."""

    def __init__(self, rows, mode="guard", key=queue):
        self.rows, self.mode, self.key = rows, mode, key
        self.seen = self.built = 0
        self.groups = {}
        self.saved = None
        self.visits = self.reads = self.posts = self.inserts = 0
        self.extensions = self.temporary = self.copies = 0
        self.tests = self.saves = self.replays = self.evictions = 0

    def _reply(self, group, limit):
        if limit is not None and limit < len(group):
            self.copies += limit
            return tuple(islice(group, limit))
        self.copies += len(group)
        return tuple(group)

    def _cursor(self, value, limit):
        # Each active label advances its own scan, resuming at the next row.
        self.reads += 1
        state = self.groups.get(value)
        if state is None:
            if len(self.groups) == 32:
                del self.groups[next(iter(self.groups))]
                self.evictions += 1
            self.inserts += 1
            state = self.groups[value] = [0, []]
        start, hits = state
        if start < len(self.rows) and (limit is None or len(hits) < limit):
            self.extensions += 1
            for i in range(start, len(self.rows)):
                row = self.rows[i]
                self.visits += 1
                if self.key(row) == value:
                    hits.append(row)
                    self.posts += 1
                    if len(hits) == limit:
                        break
            state[0] = i + 1
        return self._reply(hits, limit)

    def __call__(self, value, limit=None):
        if limit == 0 or not self.rows:
            return ()
        if self.mode == "cursor":
            return self._cursor(value, limit)
        if self.mode == "direct":
            out = []
            for row in self.rows:
                self.visits += 1
                if self.key(row) == value:
                    out.append(row)
                    if len(out) == limit:
                        break
            self.temporary += len(out)
            return self._reply(out, limit)

        n, h, b = len(self.rows), self.seen, self.built
        if self.saved is not None:
            self.tests += 1
            old_key, reply = self.saved
            if old_key == value and (h == n or (limit is not None and limit <= len(reply))):
                self.replays += 1
                if limit is not None and limit < len(reply):
                    self.copies += limit
                    return reply[:limit]
                return reply

        head = ()
        if b:
            self.reads += 1
            head = self.groups.get(value, ())
            if b == n or (limit is not None and len(head) >= limit):
                return self._reply(head, limit)

        # 'first' indexes every visit. 'second' and 'guard' index revisits.
        stop = n if self.mode == "first" else h
        out = list(head)
        self.extensions += 1
        for i in range(b, n):
            row = self.rows[i]
            label = self.key(row)
            self.visits += 1
            if i < stop:
                self.reads += 1
                bucket = self.groups.get(label)
                if bucket is None:
                    self.inserts += 1
                    bucket = self.groups[label] = []
                self.posts += 1
                bucket.append(row)
            if label == value:
                out.append(row)
                if len(out) == limit:
                    break
        end = i + 1
        self.built, self.seen = min(end, stop), max(end, h)
        self.temporary += len(out)
        result = self._reply(out, limit)
        if self.mode == "guard" and end >= h:
            self.saved = None
            if end > h and len(result) <= 8:
                self.saves += 1
                self.saved = (value, result)
        return result


MODES = ("direct", "cursor", "first", "second", "guard")


def traces(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    # Arrival order in a frozen ready list. Twelve frequent queues at its head.
    labels = [pick(12) if i < 192 else 12 + pick(84) for i in range(2048)]
    labels[1900 + pick(64)] = 96
    labels[1964 + pick(64)] = 97
    rows = tuple((label, i, 1 + pick(9)) for i, label in enumerate(labels))
    regular = [(pick(12), 1 + pick(4)) for _ in range(128)]
    polls = [(None, 2, 3, 5)[pick(4)] for _ in range(16)]
    for name in ("one", "alternate", "near", "single"):
        requests = regular.copy()
        for j, limit in enumerate(polls):
            if name == "single" and j:
                break
            label = 96 + (j % 2 if name == "alternate" else 0)
            requests[8 * j + 7] = (label, 1 if name == "near" else limit)
        yield name, rows, requests
    yield "two-miss", rows, [(98, None), (99, 1)]


def verify(rows, requests, report=False):
    engines = [Select(rows, mode) for mode in MODES]
    history = []
    h = b = 0
    for value, limit in requests:
        expected = tuple(row for row in rows if row[0] == value)[:limit]
        before = engines[0].visits
        answers = [engine(value, limit) for engine in engines]
        depth = engines[0].visits - before
        h, b = sorted((h, b, depth), reverse=True)[:2]
        assert engines[2].visits == engines[2].posts == h
        assert engines[3].visits == h + b and engines[3].posts == b
        assert engines[4].visits == h + engines[4].posts <= h + b
        for answer in answers:
            assert type(answer) is tuple and answer == expected
            assert all(a is b for a, b in zip(answer, expected))
        history.append((answers, expected))
    if report:
        for engine in engines:
            print(f"{engine.mode:7}", engine.visits, engine.reads, engine.inserts,
                  engine.posts, engine.extensions, engine.temporary, engine.copies,
                  engine.tests, engine.saves, engine.replays, engine.evictions)
        del engine
    del engines
    assert all(answer == expected for answers, expected in history for answer in answers)


def checks():
    choices = ((0, 0), (0, 1), (0, 2), (0, None), (1, 1), (2, None))
    count = 0
    for n in range(5):
        for labels in product(range(2), repeat=n):
            rows = tuple((value, i) for i, value in enumerate(labels))
            for requests in product(choices, repeat=3):
                verify(rows, requests)
                count += 1
    verify(tuple((i % 2, i) for i in range(48)),
           [(0, 7), (0, 3), (0, 8), (0, 9), (0, None), (0, 4), (1, 10**30)])
    verify(tuple((i, i) for i in range(40)), [(i, None) for i in range(40)] * 2)
    print(count, "tiny traces plus guard boundary and cursor eviction checks passed.")


if __name__ == "__main__":
    checks()
    print("mode    visits reads inserts posts extensions temporary copies tests saves replays evictions")
    for seed in (17, 83):
        for name, rows, requests in traces(seed):
            print(seed, name, len(requests), "queries")
            verify(rows, requests, True)
