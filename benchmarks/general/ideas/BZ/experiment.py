"""Lazy verification by racing distinct writes against ordered prior reads."""

from collections import OrderedDict
from dataclasses import dataclass


@dataclass
class Work:
    puts: int = 0       # common input writes
    calls: int = 0      # actual callback evaluations
    reads: int = 0      # cell reads by callbacks, including repeats
    moves: int = 0      # timestamp assignments with a recency list update
    recent: int = 0     # changed keys looked up in a certificate
    stamps: int = 0     # recent timestamp probes including any lookahead
    shared: int = 0     # recent lookups also comparing a current value
    prior: int = 0      # old-order value comparisons
    hits: int = 0
    bypass: int = 0     # untracked pulls in the guarded variant
    marks: int = 0      # trace assignments, including repeats
    builds: int = 0
    added: int = 0      # distinct trace entries installed
    dropped: int = 0    # distinct trace entries released


class Direct:
    def __init__(self, cells, functions):
        self.cells = list(cells)
        self.functions = tuple(functions)
        self.work = Work()

    def put(self, i, value):
        self.cells[i] = value
        self.work.puts += 1

    def read(self, i):
        self.work.reads += 1
        return self.cells[i]

    def pull(self, q):
        self.work.calls += 1
        return self.functions[q](self.read)


@dataclass
class Entry:
    stamp: int
    trace: dict
    answer: object


class Reuse(Direct):
    """Fixed pure queries on a dense integer store. See idea.md for contract."""

    def __init__(self, cells, functions, mode="race"):
        super().__init__(cells, functions)
        assert mode in ("old", "recent", "race", "guard")
        self.mode = mode
        self.epoch = 0
        self.latest = OrderedDict()
        self.cache = [None] * len(self.functions)
        self.strikes = [0] * len(self.functions)
        self.skip = [0] * len(self.functions)

    def put(self, i, value):
        super().put(i, value)
        self.epoch += 1
        if self.mode != "old":
            self.latest[i] = self.epoch
            self.latest.move_to_end(i)
            self.work.moves += 1

    def _valid(self, entry):
        seen = entry.trace
        if entry.stamp == self.epoch or not seen:
            return True
        w = self.work
        if self.mode == "old":
            for i, before in seen.items():
                w.prior += 1
                if self.cells[i] != before:
                    return False
            return True

        both = self.mode != "recent"
        older = iter(seen.items())
        for pos, (key, stamp) in enumerate(reversed(self.latest.items())):
            w.stamps += 1
            if stamp <= entry.stamp:
                return True
            # Only pay for the previous round's old read if another fresh
            # key exists. A single changed key needs no old-order scan.
            if both and pos:
                i, before = next(older)
                w.prior += 1
                if self.cells[i] != before:
                    return False
                if pos == len(seen):
                    return True
            w.recent += 1
            before = seen.get(key)
            if before is not None:  # values are plain integers
                w.shared += 1
                if self.cells[key] != before:
                    return False
        return True

    def pull(self, q):
        w = self.work
        if self.skip[q]:
            self.skip[q] -= 1
            w.bypass += 1
            return super().pull(q)

        entry = self.cache[q]
        if entry is not None:
            start = w.recent + w.prior
            valid = self._valid(entry)
            if valid:
                w.hits += 1
                entry.stamp = self.epoch
            # Optional heuristic for cheap queries. Two misses or expensive
            # validations trigger six untracked pulls, starting at this miss.
            if self.mode == "guard":
                probes = w.recent + w.prior - start
                hard = not valid or (probes > 0 and probes >= len(entry.trace))
                self.strikes[q] = self.strikes[q] + 1 if hard else 0
                if self.strikes[q] == 2:
                    self.strikes[q] = 0
                    self.skip[q] = 6
            if valid and not self.skip[q]:
                return entry.answer
            w.dropped += len(entry.trace)
            self.cache[q] = None
            if valid:
                return entry.answer
            del entry
            if self.skip[q]:
                self.skip[q] -= 1
                w.bypass += 1
                return super().pull(q)

        seen = {}

        def get(i):
            value = self.read(i)
            seen[i] = value  # overwrites keep the first insertion position
            w.marks += 1
            return value

        w.calls += 1
        result = self.functions[q](get)
        w.builds += 1
        w.added += len(seen)
        self.cache[q] = Entry(self.epoch, seen, result)
        return result


def invoice(get):
    return sum(get(2*i) * get(2*i + 1) for i in range(128))


def flood(get):
    """Accessible floor tiles, in breadth-first order from the entrance."""
    queue, visited, result = [0], {0}, []
    for tile in queue:
        if get(tile):
            continue
        result.append(tile)
        x, y = tile % 12, tile // 12
        for u, v in ((x+1, y), (x, y+1), (x-1, y), (x, y-1)):
            i = u + 12*v
            if 0 <= u < 12 and 0 <= v < 12 and i not in visited:
                visited.add(i)
                queue.append(i)
    return tuple(result)


def render(get):
    """Two-layer byte image. A negative foreground pixel is transparent."""
    pixels = bytearray()
    for i in range(128):
        fg = get(i)
        pixels.append(fg if fg >= 0 else get(i+128))
    return bytes(pixels)


def panel(get):
    return sum(get(i) for i in range(1, 129)) if get(0) else 0


def scenarios():
    # Pull once initially and once after each batch. No cache sees the batches.
    batches = []
    for t in range(1, 33):
        edits = [(256 + t, t)]
        if t % 8 == 0:
            edits.append((2*t, -t))
        batches.append(edits)
    yield "invoice", [3, 50]*128 + [0]*33, invoice, batches

    floor = [0]*72 + [1]*12 + [0]*60
    batches = []
    for t in range(1, 33):
        edits = [(84 + t, 1)]
        if t % 8 == 0:
            edits.append((77, 1 - (t // 8) % 2))
        batches.append(edits)
    yield "flood", floor, flood, batches

    batches = []
    for t in range(1, 33):
        edits = [(128+t, b) for b in range(16)]
        if t % 8 == 0:
            edits.append((t, -1))
        batches.append(edits)
    yield "render", [100]*128 + [0]*128, render, batches

    # One event turns a large report into a one-read query. A background
    # import then pushes its decisive write behind 128 other distinct cells.
    store = [1]*129 + [0]*128
    imports = [[(i, t) for i in range(129, 257)] for t in range(1, 33)]
    yield "collapse", store, panel, [[(0, 0)] + imports[0]]
    yield "dense-hit", store, panel, imports
    yield "late-miss", store, panel, [
        [(128, -t)] + batch for t, batch in enumerate(imports, 1)
    ]


def run(engine, batches):
    answers = [engine.pull(0)]
    for batch in batches:
        for i, value in batch:
            engine.put(i, value)
        answers.append(engine.pull(0))
    return answers


def demo():
    print("case mode pulls", *vars(Work()), "index live")
    for name, cells, query, batches in scenarios():
        for mode in ("direct", "old", "recent", "race", "guard"):
            if mode == "direct":
                engine = Direct(cells, [query])
                expected = run(engine, batches)
                index = 0
            else:
                engine = Reuse(cells, [query], mode)
                answers = run(engine, batches)
                assert all(type(a) is type(b) and a == b
                           for a, b in zip(answers, expected, strict=True))
                index = len(engine.latest)
            w = engine.work
            assert w.calls + w.hits == len(expected)
            print(name, mode, len(expected), *vars(w).values(), index, w.added-w.dropped)


if __name__ == "__main__":
    demo()
