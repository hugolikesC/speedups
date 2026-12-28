"""Online first-match queries. Run directly for deterministic operation counts."""


def direct(rows, project, matches):
    def find(query):
        for pos, row in enumerate(rows):
            if matches(project(row), query):
                return pos
        return None
    return find


class Prefix:
    """Index positions on their second visit. Return the first matching index or None."""

    __slots__ = ("rows", "project", "matches", "factory", "admit", "end",
                 "index", "seen", "built", "off")

    def __init__(self, rows, project, matches, factory, *, admit=None, first=False):
        self.rows, self.project, self.matches = rows, project, matches
        self.factory, self.admit = factory, admit
        self.index = None
        self.end = len(rows)
        self.built = 0
        self.seen = self.end if first else 0  # first=True is the one-visit control.
        self.off = False

    def __call__(self, query):
        rows, project, matches = self.rows, self.project, self.matches
        if self.index is not None:
            hit = self.index.get(query)
            if hit is not None or self.built == self.end:
                return hit

        # The index ruled out [0, built). Promote just the overlap on this pass.
        i = self.built
        while i < self.seen:
            key = project(rows[i])
            if self.admit is not None and not self.admit(key):
                # No restart. The earlier prefix has already failed this query.
                self.index = None
                self.off = True
                self.built = self.seen = 0
            else:
                if self.index is None:
                    self.index = self.factory()
                self.index.add(key, i)
                self.built = i + 1
            if matches(key, query):
                return i
            i += 1

        # Unseen rows stay on the direct path. So do all rows after a veto.
        for j in range(i, self.end):
            if matches(project(rows[j]), query):
                if not self.off:
                    self.seen = j + 1
                return j
        if not self.off:
            self.seen = self.end
        return None


class ByKey:
    def __init__(self):
        self.entries = {}

    def add(self, key, pos):
        self.entries.setdefault(key, pos)

    def get(self, query):
        return self.entries.get(query)

    def __len__(self):
        return len(self.entries)


class ByTerm(ByKey):
    def add(self, words, pos):
        for word in words:
            self.entries.setdefault(word, pos)


class AtLeast:
    """Only a strict record high can be the first value reaching a threshold."""

    def __init__(self):
        from bisect import bisect_left
        self.bisect = bisect_left
        self.highs, self.positions = [], []

    def add(self, value, pos):
        if not self.highs or value > self.highs[-1]:
            self.highs.append(value)
            self.positions.append(pos)

    def get(self, query):
        i = self.bisect(self.highs, query)
        return self.positions[i] if i < len(self.highs) else None

    def __len__(self):
        return len(self.highs)


def eager(rows, project, factory):
    index = factory()
    for i, row in enumerate(rows):
        index.add(project(row), i)
    return index.get


class Work:
    def __init__(self):
        self.visits = self.tests = self.units = self.tokens = 0
        self.setup = self.builds = self.guards = self.added = self.updates = 0
        self.gets = self.bisect_bound = self.peak = self.held = 0


def measure(rows, project, matches, index_type, requests, method, admit=None):
    """Instrument the projection, predicate and index independently of the selector."""
    w = Work()

    def view(row):
        w.visits += 1
        if type(row) is bytes or type(row) is str:
            w.units += len(row)
        key = project(row)
        if index_type is ByTerm:
            w.tokens += len(key)
        return key

    def test(key, q):
        w.tests += 1
        return matches(key, q)

    def guard(key):
        w.guards += 1
        return admit(key)

    class Meter:
        def __init__(self):
            w.builds += 1
            self.index = index_type()

        def add(self, key, pos):
            w.added += 1
            if index_type is ByTerm:
                w.updates += len(key)
            elif index_type is AtLeast:
                w.updates += int(bool(len(self.index)))
            else:
                w.updates += 1
            self.index.add(key, pos)
            w.held = len(self.index)
            w.peak = max(w.peak, w.held)

        def get(self, q):
            w.gets += 1
            if index_type is AtLeast:
                w.bisect_bound += len(self.index).bit_length()
            return self.index.get(q)

    if method == "direct":
        find = direct(rows, view, test)
    elif method == "eager":
        find = eager(rows, view, Meter)
    elif method in ("first", "second"):
        find = Prefix(rows, view, test, Meter, first=method == "first",
                      admit=guard if admit is not None else None)
    else:
        raise ValueError(method)
    w.setup = w.visits
    result = [find(q) for q in requests]
    if isinstance(find, Prefix) and find.off:
        w.held = 0
    return result, w


def examples():
    import json
    from operator import contains, eq, ge

    # Ordered configuration sources can declare a setting more than once.
    rules = tuple(json.dumps({"rule": {"name": f"flag{i}"}}).encode() for i in range(512))
    read = lambda line: json.loads(line)["rule"]["name"]
    yield "rules", rules, read, eq, ByKey, ("absent", "flag479", "flag495", "flag463")
    yield "skew", rules, read, eq, ByKey, ("absent", "flag24", "flag16", "flag28")
    yield "stop", rules, read, eq, ByKey, ("absent", "other")

    # Earliest available slot with enough capacity, in original calendar order.
    slots = tuple((i, i // 16 + int(i % 16 == 0)) for i in range(512))
    yield "slots", slots, lambda row: row[1], ge, AtLeast, (31, 33, 32, 30)

    # Earliest paragraph containing a whole word, preserving the first duplicate.
    pages = tuple(f"section {i // 8} detail topic{i}" for i in range(512))
    words = lambda line: line.casefold().split()
    yield "manual", pages, words, contains, ByTerm, ("absent", "topic479", "topic495", "topic463")
    wide = tuple(" ".join(f"w{i}_{j}" for j in range(64)) for i in range(32))
    yield "wide", wide, words, contains, ByTerm, ("absent", "other", "w31_0", "w30_0")


def main():
    print("case method results", *vars(Work()))
    for name, rows, project, matches, index, queries in examples():
        expected = list(map(direct(rows, project, matches), queries))
        methods = ["direct", "eager", "first", "second"]
        if index is ByTerm:
            methods.append("guarded")
        for mode in methods:
            guard = (lambda keys: len(keys) <= 8) if mode == "guarded" else None
            got, w = measure(rows, project, matches, index, queries,
                             "second" if guard else mode, guard)
            if got != expected:
                raise AssertionError((name, mode, got, expected))
            print(name, mode, got, *vars(w).values())


if __name__ == "__main__":
    main()
