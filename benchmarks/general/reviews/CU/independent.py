"""Work counts for ordered warehouse distance requests. No dependencies."""

from collections import Counter
from random import Random


# Unchanged implementation under review.
def direct(build, tasks, source):
    read = source.get
    return tuple(build(task, read) for task in tasks)


_PAGE = 8


def _changes(guard, get):
    dirty, witness = 0, None
    for key, (old, users) in guard.items():
        now = get(key)
        if now is not old:
            dirty |= users
            witness = key, now
    return dirty, witness


class LastMap:
    """Same call as direct. Keep one generation of answers and read guards."""

    def __init__(self):
        self.build = self.tasks = self.result = None
        self.guards = ()
        self.probes = {}

    def __call__(self, build, tasks, source):
        get = source.get
        same_code = self.build is build
        same_tasks = self.tasks is tasks
        dirty = None
        if same_code and same_tasks:
            if self.probes:
                # Witnesses can only *decline* caching. No answer survives here.
                now = {k: get(k) for k in self.probes}
                if all(v is not self.probes[k] for k, v in now.items()):
                    self.probes = now
                    return direct(build, tasks, source)
            else:
                dirty = tuple(_changes(g, get) for g in self.guards)
                count = sum(mask.bit_count() for mask, _ in dirty)
                if not count:
                    return self.result
                if count == len(tasks):
                    # Every output missed. Keep at most three failed keys.
                    self.probes = dict(dirty[p][1] for p in (0, len(dirty) // 2, -1))
                    self.guards, self.result = (), None
                    return direct(build, tasks, source)

        guards = []

        def produce():
            def read(key):
                entry = seen.get(key)
                value, users = (get(key), 0) if entry is None else entry
                seen[key] = value, users | bit
                return value

            for page, lo in enumerate(range(0, len(tasks), _PAGE)):
                hi = min(lo + _PAGE, len(tasks))
                mask = -1 if dirty is None else dirty[page][0]
                if not mask:
                    guards.append(self.guards[page])
                    for i in range(lo, hi):
                        yield self.result[i]
                    continue
                # Only clean users can carry dependencies into the new guard.
                if dirty is None:
                    seen = {}
                else:
                    seen = {k: (v, bits & ~mask)
                            for k, (v, bits) in self.guards[page].items()
                            if bits & ~mask}
                guards.append(seen)
                for i in range(lo, hi):
                    bit = 1 << (i - lo)
                    yield build(tasks[i], read) if bit & mask else self.result[i]

        result = tuple(produce())
        self.build, self.tasks = build, tasks
        self.guards, self.result, self.probes = guards, result, {}
        return result


_MISSING = object()


def within(build, tasks, source, counts):
    """Optimized baseline with task and source deduplication in one job."""
    answers, values = {}, {}

    def read(k):
        v = values.get(k, _MISSING)
        if v is _MISSING:
            v = values[k] = source.get(k)
        return v

    def results():
        for task in tasks:
            v = answers.get(task, _MISSING)
            if v is _MISSING:
                v = answers[task] = build(task, read)
            yield v

    result = tuple(results())
    counts["matches"] += len(tasks)
    counts["installs"] += len(answers)
    counts["local_values"] += len(values)
    return result


class ByTask:
    """Reuse traces by immutable argument, sharing lookup values within a job."""

    def __init__(self):
        self.build, self.previous = None, {}

    def __call__(self, build, tasks, source, counts):
        previous = self.previous if self.build is build else {}
        current, values = {}, {}

        def lookup(k):
            v = values.get(k, _MISSING)
            if v is _MISSING:
                v = values[k] = source.get(k)
            return v

        def results():
            def read(k):
                value = trace[k] = lookup(k)
                return value

            for task in tasks:
                record = current.get(task)
                if record is None:
                    record = previous.get(task)
                    if record is not None:
                        for k, old in record[1].items():
                            counts["checks"] += 1
                            if lookup(k) is not old:
                                record = None
                                break
                    if record is None:
                        trace = {}
                        answer = build(task, read)
                        record = answer, trace
                    current[task] = record
                yield record[0]

        result = tuple(results())
        counts["matches"] += len(tasks) + len(current)
        counts["installs"] += len(current)
        counts["local_values"] += len(values)
        self.build, self.previous = build, current
        return result


# Each immutable floor plan is a 10x10 interior plus a closed border.
_W = 12


class Wave:
    """A single-source BFS, pausable after any whole vertex expansion."""

    def __init__(self, board, start, counts):
        self.board = board
        self.dist = [-1] * len(board)
        self.dist[start] = self.head = 0
        self.queue = [start]
        counts["starts"] += 1
        counts["queued"] += 1

    def to(self, goal, counts):
        queue, dist = self.queue, self.dist
        before, size = self.head, len(queue)
        while dist[goal] < 0 and self.head < len(queue):
            p = queue[self.head]
            self.head += 1
            for q in (p - _W, p - 1, p + 1, p + _W):
                if self.board[q] and dist[q] < 0:
                    dist[q] = dist[p] + 1
                    queue.append(q)
        counts["visits"] += self.head - before
        counts["queued"] += len(queue) - size
        return dist[goal]


def resolve(zone, read):
    alternate = read(~zone)
    key = zone if alternate is None else alternate
    return key, read(key)


class ByOrigin:
    """Specialist. Continue a search across destinations and adjacent jobs."""

    def __init__(self):
        self.previous = {}

    def __call__(self, tasks, source, counts):
        zones, active = {}, {}

        def results():
            for zone, start, goal in tasks:
                if zone not in zones:
                    zones[zone] = resolve(zone, source.get)
                key, board = zones[zone]
                root = key, start
                wave = active.get(root)
                if wave is None:
                    wave = self.previous.get(root)
                    if wave is not None:
                        counts["checks"] += 1
                    if wave is None or wave.board is not board:
                        wave = Wave(board, start, counts)
                    active[root] = wave
                yield wave.to(goal, counts)

        result = tuple(results())
        counts["matches"] += len(tasks) + len(active)
        counts["installs"] += len(active)
        counts["local_values"] += len(zones)
        counts["zone_probes"] += 2 * len(tasks)
        counts["peak_waves"] = max(counts["peak_waves"], len(active))
        counts["peak_slots"] = max(counts["peak_slots"], sum(
            len(w.board) + len(w.queue) for w in active.values()))
        self.previous = active
        return result


class Source:
    def __init__(self, counts):
        self.counts = counts

    def get(self, key):
        self.counts["gets"] += 1
        return self.data.get(key)


def recipe(counts):
    def distance(task, read):
        zone, start, goal = task
        _, board = resolve(zone, read)
        return Wave(board, start, counts).to(goal, counts)
    return distance


def workload(seed):
    random = Random(seed).random

    def draw(n):
        return int(n * random())

    def floor():
        grid = bytearray(_W ** 2)
        for y in range(1, 11):
            for x in range(1, 11):
                grid[_W * y + x] = x in (1, 10) or y in (1, 10) or draw(5) > 0
        return bytes(grid)

    def permute(rows):
        rows = list(rows)
        for i in range(len(rows) - 1, 0, -1):
            j = draw(i + 1)
            rows[i], rows[j] = rows[j], rows[i]
        return tuple(rows)

    zones = range(8)
    boards = {z: floor() for z in zones}
    initial = boards.copy()
    roots = [(z, _W + x) for z in zones for x in permute(range(1, 11))[:3]]
    pool = [(z, s, 10 * _W + x) for z, s in roots
            for x in permute(range(1, 11))[:2]]
    fixed = permute(pool + [pool[draw(len(pool))] for _ in range(16)])
    near = tuple((z, _W + x, _W + x + 1) for z in zones for x in range(1, 9))
    offsets = [draw(10) for _ in roots]
    order = permute(zones)
    for t in range(10):
        if t in (1, 5, 9):
            boards[order[t // 4]] = floor()
        elif t in (2, 6):
            a, b = order[t // 4:t // 4 + 2]
            boards[~a] = b
        elif t in (3, 7):
            boards[order[t // 4]] = floor()  # currently hidden by a redirect
        elif t in (4, 8):
            del boards[~order[t // 4 - 1]]
        moving = tuple((z, s, 10 * _W + 1 + (t + offset) % 10)
                       for (z, s), offset in zip(roots, offsets))
        yield {
            "fixed": (fixed, boards.copy()),
            "shuffle": (permute(fixed), boards.copy()),
            "moving": (moving, initial),
            "near": (near, {z: floor() for z in zones}),
        }


def run(method, series):
    c = Counter()
    build, source = recipe(c), Source(c)
    original, keyed, specialist = LastMap(), ByTask(), ByOrigin()
    replies = []
    for job, (tasks, data) in enumerate(series):
        source.data = data
        n = len(tasks)
        c["requests"] += n
        before = c["starts"]
        c["slots"] += n
        if method == "direct":
            answer = direct(build, tasks, source)
        elif method == "within":
            answer = within(build, tasks, source, c)
        elif method == "origin":
            answer = specialist(tasks, source, c)
        elif method == "keyed":
            answer = keyed(build, tasks, source, c)
            c["trace_writes"] += 2 * (c["starts"] - before)
            c["peak_records"] = max(c["peak_records"], len(keyed.previous))
        elif method == "original":
            old = original.result
            same = original.build is build and original.tasks is tasks
            guards = original.guards if same else ()
            c["checks"] += sum(map(len, guards)) + (len(original.probes) if same else 0)
            c["pages"] += len(guards)
            answer = original(build, tasks, source)
            if answer is old:
                c["slots"] -= n
                c["whole"] += 1
            elif original.probes:
                c["bypass"] += 1
                c["bypass_reads"] += 2 * (c["starts"] - before)
                c["probe_writes"] += len(original.probes)
            else:
                c["trace_writes"] += 2 * (c["starts"] - before)
                c["installs"] += len(original.guards)
                c["peak_guards"] = max(c["peak_guards"], sum(map(len, original.guards)))
                for j, guard in enumerate(original.guards):
                    if not guards or guard is not guards[j]:
                        c["new_entries"] += len(guard)
                        if guards:
                            c["prune"] += len(guards[j])
        if job == 0:
            c["cold_starts"], c["cold_gets"] = c["starts"], c["gets"]
        replies.append(answer)
    if method == "original":
        fresh = c["gets"] - c["checks"] - c["bypass_reads"]
        c["carried"] = c["new_entries"] - fresh
        assert 0 <= c["carried"] <= c["prune"]
    # Only immutable returned answers survive engine destruction.
    return replies, c


def edges():
    # A corridor with an isolated open square. Exercise pause and resume,
    # reversed order, a later shortcut and saved distance tuples.
    grid = bytearray(_W ** 2)
    for i in (13, 14, 15, 27, 39, 37, 98):
        grid[i] = 1
    grid[38] = 1
    board = bytes(grid)
    grid[25] = 1
    tasks = tuple((0, 13, i) for i in (14, 37, 13, 98, 14))
    jobs = [(tasks, {0: board}), (tasks[::-1], {0: board}),
            (tasks, {0: bytes(grid)}), ((), {}), (tasks, {0: board})]
    old = (1, 6, 0, -1, 1)
    for method in ("direct", "within", "original", "keyed", "origin"):
        replies, _ = run(method, jobs)
        assert replies == [old, old[::-1], (1, 2, 0, -1, 1), (), old]

    cache, c = ByTask(), Counter()

    def value(t, read):
        return read(t)

    def revised(t, read):
        return (read(t),)

    data = {0: (7,), 1: (9,)}
    held = cache(value, (0, 1, 0), data, c)
    assert cache(revised, (1, 0), data, c) == (((9,),), ((7,),))
    assert cache(value, (1, 0), data, c) == ((9,), (7,))
    data[0] = tuple([7])
    assert cache(value, (0,), data, c)[0] is data[0]
    del cache
    assert held == ((7,), (9,), (7,)) and held[0] is not data[0]


def check():
    edges()
    totals = {}
    for seed in (37, 89):
        snapshots = list(workload(seed))
        for name in snapshots[0]:
            series = [step[name] for step in snapshots]
            for method in ("direct", "within", "original", "keyed", "origin"):
                actual, counts = run(method, series)
                if method == "direct":
                    expected = actual
                assert all(type(reply) is tuple for reply in actual)
                assert actual == expected
                summary = totals.setdefault((name, method), Counter())
                for k, v in counts.items():
                    if k.startswith("peak_"):
                        summary[k] = max(summary[k], v)
                    else:
                        summary[k] += v
    for (name, method), summary in totals.items():
        print(name, method, dict(summary))
    print("OK")


if __name__ == "__main__":
    check()
