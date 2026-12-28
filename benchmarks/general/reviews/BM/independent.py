"""A bounded first-read decision tree and an independent palette workload."""

from collections import Counter, OrderedDict, deque

LIMIT, READS = 64, 8


class Trace:
    def __init__(self, row, stats):
        self.row, self.stats, self.observed = row, stats, {}

    def __getitem__(self, index):
        x = self.row[index]
        self.stats["forwarded"] += 1
        if len(self.observed) <= READS:
            self.stats["tracked"] += 1
            self.observed[index if index >= 0 else index + len(self.row)] = x
        return x


class Prefix:
    """Next new column and value edges, or (None, answer) at a leaf."""

    def __init__(self, fn, stats):
        self.fn, self.c = fn, stats
        self.root = None
        self.queue = deque()
        self.failures = self.skip = 0

    def _remove(self, node, values, depth):
        if depth == len(values):
            return True
        edges, value = node[1], values[depth]
        self.c["evict_lookups"] += 1
        if self._remove(edges[value], values, depth + 1):
            del edges[value]
            self.c["edge_deletes"] += 1
        if edges:
            return False
        self.c["pruned"] += 1
        return True

    def _add(self, node, fields, values, depth, answer):
        if depth == len(fields):
            assert node is None
            return None, answer
        field, value = fields[depth], values[depth]
        if node is None:
            node = (field, {})
            self.c["builds"] += 1
        assert node[0] == field
        edges = node[1]
        self.c["store_lookups"] += 1
        child = edges.get(value)
        updated = self._add(child, fields, values, depth + 1, answer)
        if child is None:
            edges[value] = updated
            self.c["edge_inserts"] += 1
        return node

    def __call__(self, row):
        c = self.c
        if self.skip:
            self.skip -= 1
            c["bypass"] += 1
            return self.fn(row)
        node = self.root
        while node is not None:
            field, payload = node
            if field is None:
                self.failures = 0
                return payload
            c["probes"] += 1
            c["fields"] += 1
            node = payload.get(row[field])
        obs = Trace(row, c)
        result = self.fn(obs)
        self.failures += 1
        if self.failures == 32:
            self.failures, self.skip = 0, 96
        if len(obs.observed) > READS:
            c["wide"] += 1
            return result
        if len(self.queue) == LIMIT:
            if self._remove(self.root, self.queue.popleft(), 0):
                self.root = None
            c["evicted"] += 1
        fields, values = tuple(obs.observed), tuple(obs.observed.values())
        c["copied"] += 2 * len(values)
        self.root = self._add(self.root, fields, values, 0, result)
        self.queue.append(values)
        c["stores"] += 1
        return result


def color(i):
    return (73*i % 256, (61*i + i//256) % 256, (35*i + 2) % 256)


PALETTE = tuple(color(11*j) for j in range(48))


def nearest(row, start):
    """Full squared RGB distance scan. Earliest palette position wins ties."""
    winner = None
    for rank, (r, g, b) in enumerate(PALETTE):
        d = ((row[start] - r)**2 + (row[start + 1] - g)**2
             + (row[start + 2] - b)**2)
        candidate = d, rank
        if winner is None or candidate < winner:
            winner = candidate
    return winner


def make_rows(select):
    rows = []
    for i in range(384):
        phase, which = select(i)
        rgb = tuple(x for j in range(4)
                    for x in color(which if j == phase % 4 else 500 + 4*i + j))
        rows.append((9*i % 37, phase) + rgb)
    return tuple(rows)


def cases():
    yield "two", make_rows(lambda i: (i % 2, i % 16)), False
    yield "four", make_rows(lambda i: (i % 4, i % 16)), False
    yield "repeated", make_rows(lambda i: (i % 2, i % 16)), True
    # Two active layers as in "two", but the raw frame number never repeats.
    yield "frame", make_rows(lambda i: (4*(i//2) + i % 2, i % 16)), False
    yield "pause", make_rows(lambda i: (0, i % 33)), False
    yield "unique", make_rows(lambda i: (i % 2, i)), False
    yield "pairs", make_rows(lambda i: (i//2 % 4, i//2)), False


def projected(rows):
    """Independent specialist. Extract only the chosen color, once per row."""
    cache, output, c = OrderedDict(), [], Counter()
    for row in rows:
        k = 2 + 3 * (row[1] % 4)
        rgb = row[k:k+3]
        c["fields"] += 4
        c["probes"] += 1
        value = cache.get(rgb)
        if value is None:
            value = nearest(rgb, 0)
            c["calls"] += 1
            if len(cache) == LIMIT:
                cache.popitem(last=False)
                c["evicted"] += 1
            cache[rgb] = value
            c["stores"] += 1
        output.append((row[0], value))
    c["live"] = len(cache)
    return tuple(output), c


def measured(policy, rows, repeated):
    c = Counter()

    def step(row):
        c["calls"] += 1
        k = 2 + 3 * (row[1] % 4)
        if repeated:
            return nearest(row, k)
        return nearest((row[k], row[k + 1], row[k + 2]), 0)

    fn = step if policy is None else policy(step, c)
    saved = tuple((r[0], fn(r)) for r in rows)
    c["live"] = c["stores"] - c["evicted"]
    assert 0 <= c["live"] <= LIMIT
    if policy is Prefix:
        assert len(fn.queue) == c["live"]
        c["fifo_values"] = sum(map(len, fn.queue))
        c["internal"] = c["builds"] - c["pruned"]
        assert 0 <= c["internal"] <= READS * c["live"]
    del fn
    return saved, c


def stress(policy):
    # Unequal path depths, duplicate indices, None, negative aliases and
    # continuous eviction with a hot second copy to prevent the pause.
    def branch(r):
        which = r[0] % 3
        if which == 0:
            return None
        if which == 1:
            return r[-1], r[4]
        return r[1 + r[1] % 2], r[3], r[-1]

    rows = tuple((i, j, -i, i % 2, 3*i) for i in range(192) for j in (0, 0, 1, 1))
    for f in (branch, lambda r: (), lambda r: (r[-1], r[4]) * 2):
        c = Counter()
        obj = policy(f, c)
        saved = []
        for r in rows:
            expected = f(r)
            value = obj(r)
            assert value == expected and type(value) is type(expected)
            saved.append((value, expected))
            if policy is Prefix:
                assert c["builds"] - c["pruned"] <= READS * len(obj.queue)
        del obj
        assert all(value == expected for value, expected in saved)
    for size in (8, 9):
        c = Counter()
        obj = policy(lambda r: sum(r[j] for j in range(size)), c)
        for _ in range(128):
            assert obj(tuple(range(9))) == size * (size - 1) // 2
        assert (c["stores"], c["wide"], c["bypass"]) == (
            (1, 0, 0) if size == 8 else (0, 32, 96))


def run(peer=None):
    policies = [("tree", Prefix)]
    if peer is not None:
        policies.insert(0, ("flat", peer))
    for _, policy in policies:
        stress(policy)
    common = None
    for name, rows, repeated in cases():
        reference, direct = measured(None, rows, repeated)
        expert, keyed = projected(rows)
        assert reference == expert
        if name == "two":
            common = reference
        if name in ("four", "repeated", "frame"):
            assert reference == common
        for label, policy in [("direct", None), ("RGB", None)] + policies:
            if label == "direct":
                c = direct
            elif label == "RGB":
                c = keyed
            else:
                actual, c = measured(policy, rows, repeated)
                assert actual == reference, (name, label)
            callback_fields = 1 + 3 * (len(PALETTE) if repeated else 1)
            if label == "RGB":
                callback_fields = 0  # The caller passes the already extracted key.
            loads = c["fields"] + c["write_fields"] + c["calls"] * callback_fields
            print(name, label, "candidates", c["calls"] * len(PALETTE),
                  "row_loads", loads, dict(c))
    print("Ordered outputs, retained replies and boundary checks passed.")


if __name__ == "__main__":
    run()
