"""Share read-only calculations across queued edits without dropping replies."""

from dataclasses import dataclass


@dataclass
class Work:
    # Consumer work, counted in the demonstration only.
    calls: int = 0
    reads: int = 0
    visits: int = 0
    # Last-answer cache.
    checks: int = 0
    recorded: int = 0
    # Queue index, mask construction, matching, fallback.
    indexed: int = 0
    keys: int = 0
    runs: int = 0
    masks: int = 0
    probes: int = 0
    intersections: int = 0
    bypass: int = 0


def direct(initial, queue, view, work=None):
    state = initial.copy()
    replies = []
    for patch in queue:
        state.update(patch)
        replies.append(view(state))
    return tuple(replies), state


class _Watch:
    def __init__(self, state, work):
        self.state = state
        self.work = work
        self.seen = {}

    def __getitem__(self, key):
        self.work.recorded += 1
        value = self.state[key]
        self.seen[key] = value
        return value


def adjacent(initial, queue, view, work=None):
    """Reuse the latest result until an actual dependency changes."""
    work = work or Work()
    state = initial.copy()
    watch = _Watch(state, work)
    replies = []
    for patch in queue:
        dirty = not replies
        if not dirty:
            for key, value in patch.items():
                work.checks += 1
                if key in watch.seen and watch.seen[key] != value:
                    dirty = True
                    break
        state.update(patch)
        if dirty:
            watch.seen.clear()
            reply = view(watch)
        replies.append(reply)
    return tuple(replies), state


class _Batch:
    """Index edit positions now. Form masks only for keys actually read."""

    def __init__(self, state, patches, work):
        self.state = state
        self.patches = patches
        self.work = work
        self.index = {}
        for pos, patch in enumerate(patches):
            for key in patch:
                positions = self.index.get(key)
                if positions is None:
                    self.index[key] = [pos]
                else:
                    positions.append(pos)
                work.indexed += 1
        work.keys += len(self.index)

    def _partition(self, key, current, positions):
        groups = {}
        high = (1 << len(self.patches)) - 1
        for pos in reversed(positions):
            if pos <= self.pos:
                break
            low = (1 << pos) - 1
            value = self.patches[pos][key]
            groups[value] = groups.get(value, 0) | (high ^ low)
            high = low
            self.work.runs += 1
        # The current value fills the gap up to the first later edit.
        span = high ^ ((1 << self.pos) - 1)
        groups[current] = groups.get(current, 0) | span
        self.work.runs += 1
        self.work.masks += len(groups)
        self.index[key] = groups
        return groups

    def __getitem__(self, key):
        value = self.state[key]
        if self.matches:
            self.work.probes += 1
            entry = self.index.get(key)
            if entry is not None:
                if type(entry) is list:
                    entry = self._partition(key, value, entry)
                self.matches &= entry[value]
                self.work.intersections += 1
        return value


def coalesce(initial, queue, view, work=None, *, guard=True):
    """Produce every result in order and the final mapping. Queue is sized."""
    work = work or Work()
    state = initial.copy()
    replies = [None] * len(queue)
    for base in range(0, len(queue), 64):
        patches = queue[base:base + 64]
        n = len(patches)
        if guard and (n < 8 or sum(map(len, patches)) > 4 * n):
            work.bypass += n
            for i, patch in enumerate(patches):
                state.update(patch)
                replies[base + i] = view(state)
            continue
        batch = _Batch(state, patches, work)
        pending = (1 << n) - 1
        trials = copies = 0
        for i, patch in enumerate(patches):
            state.update(patch)
            bit = 1 << i
            if not pending & bit:
                continue
            pending ^= bit
            if batch is None:
                work.bypass += 1
                replies[base + i] = view(state)
                continue

            batch.pos = i
            batch.matches = pending
            reply = view(batch)
            replies[base + i] = reply
            matches = batch.matches
            pending ^= matches
            while matches:
                j = matches.bit_length() - 1
                replies[base + j] = reply
                matches ^= 1 << j
                copies += 1
            trials += 1
            if guard and trials == 4:
                if copies < 4:
                    batch = None
                trials = copies = 0
        del batch
    return tuple(replies), state


# Demonstration only. These counters never affect a decision or reply.
class _Meter:
    def __init__(self, mapping, work):
        self.mapping = mapping
        self.work = work

    def __getitem__(self, key):
        self.work.reads += 1
        return self.mapping[key]


def quote(m, work):
    first = 1 + 16 * m[0]
    subtotal = 0
    for i in range(16):
        work.visits += 1
        subtotal += (1 + i % 3) * m[first + i]
    return subtotal


def layout(m, work):
    page = m[0]
    width = m[1]
    revision = m[2 + page]
    lines = []
    used = 0
    for i in range(120):
        work.visits += 1
        word = 1 + ((i * 7 + page * 3 + revision * (i % 7)) % 13)
        if used + 1 + word > width:
            lines.append(used)
            used = 0
        used += word + int(used != 0)
    return tuple(lines + [used])


def appointment(m, work):
    free = 0
    for slot in range(m[0], 129):
        work.visits += 1
        free = 0 if m[slot] else free + 1
        if free == 3:
            return slot - 2
    return None


def identity(m, work):
    return m[0]


def examples():
    prices = {i: 50 + i for i in range(65)}
    yield "quote", prices, [{0: i % 4, i + 1: 150 + i} for i in range(64)], quote
    pages = {0: 0, 1: 40, 2: 0, 3: 0, 4: 0}
    edits = [{0: i % 3, 1: 40 + 12 * (i % 2), 2 + i // 22: i + 1}
             for i in range(64)]
    yield "layout", pages, edits, layout
    calendar = {i: int(i % 5 == 0) for i in range(129)}
    for name, step in (("slots", 37), ("frontier", 1)):
        edits = []
        for i in range(64):
            slot = 1 + step * i % 128
            edits.append({0: 1 + 8 * (i % 4), slot: 1 - calendar[slot]})
        yield name, calendar, edits, appointment
    yield "unique", {0: 0}, [{0: i} for i in range(64)], identity
    yield "late", {0: 0}, [{0: min(i, 4)} for i in range(64)], identity
    yield "sparse", prices, [{64: 200 + i, 0: 0} for i in range(64)], quote
    yield "wide", prices, [{j: i for j in range(8)} for i in range(64)], identity


def measure(method, initial, queue, task, **options):
    work = Work()

    def observed(mapping):
        work.calls += 1
        return task(_Meter(mapping, work), work)

    result = method(initial, queue, observed, work, **options)
    return result, work


def main():
    print("case Q W method calls reads visits checks recorded indexed keys runs "
          "masks probes intersections bypass")
    for name, initial, queue, task in examples():
        expected = direct(initial, queue, lambda m: task(m, Work()))
        methods = (("direct", direct, {}), ("adjacent", adjacent, {}),
                   ("group", coalesce, {}), ("open", coalesce, {"guard": False}))
        for label, method, options in methods:
            actual, work = measure(method, initial, queue, task, **options)
            assert actual == expected, (name, label)
            print(name, len(queue), sum(map(len, queue)), label, *vars(work).values())


if __name__ == "__main__":
    main()
