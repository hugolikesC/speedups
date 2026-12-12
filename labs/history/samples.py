"""In-memory immutable snapshots for standalone tests and timing."""

from hashlib import sha256

CASES = ("once", "sparse", "churn", "distinct")


class Memory:
    calls = 0

    def __init__(self, tables, objects):
        self.tables, self.objects = tables, objects

    def revisions(self):
        return tuple(range(len(self.tables)))

    def tree(self, rev):
        return self.tables[rev].copy()

    def changes(self, revs, batched):
        # No precomputed deltas. Their discovery is charged to this plan.
        for a, b in zip(revs, revs[1:]):
            old, new = self.tables[a], self.tables[b]
            patch = {p: None for p in old if p not in new}
            patch.update((p, v) for p, v in new.items() if old.get(p) != v)
            yield patch

    def blobs(self, ids):
        return map(self.objects.__getitem__, ids)


def index(frames):
    """Create a source factory. The fixture supplies IDs like a repository would."""
    tables, objects = [], {}
    for frame in frames:
        table = {}
        for path, payload in frame.items():
            oid = sha256(payload).digest()
            if objects.setdefault(oid, payload) != payload:
                raise ValueError("Different fixture payloads share an ID")
            table[path] = oid
        tables.append(table)
    return lambda: Memory(tables, objects)


def generated(case, width, depth):
    if case not in CASES:
        raise ValueError(case)
    current = {}
    for rev in range(1 if case == "once" else depth):
        for i in range(width):
            if rev and case == "sparse" and i != rev % width:
                continue
            if rev and case == "churn" and (rev + i) % 2:
                continue
            current[f"module_{i}.py".encode()] = (
                f"LIMIT = {i + rev}\n\n"
                f"def count_{i}_{rev}(values):\n"
                "    above = 0\n"
                "    for value in values:\n"
                "        if value > LIMIT:\n"
                "            above += 1\n"
                "    return above\n"
            ).encode()
        yield current.copy()
