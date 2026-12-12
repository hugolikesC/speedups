"""Online reuse for dynamic, nested scalar queries."""

# Low bits summarize input reads. Collisions can cause extra invalidations.
# High bits count reached questions for the policy and never decide validity.
_INPUT_BITS = 1024
_QUESTION_BITS = 2048
_CELLS = 16
_PAUSE = 24


class _Sparse(dict):
    """Same miss sentinel as the dense array, without a count-sized allocation."""

    def __missing__(self, q):
        return ...


class _Engine:
    def __init__(self, initial, count, compute):
        self._data = list(initial)
        self._get = self._data.__getitem__
        self._compute = compute
        self._count = count
        self._offset = min(len(initial), _INPUT_BITS)
        self._all_inputs = (1 << self._offset) - 1
        # Empty cells mean direct mode. Otherwise memo entries are mutable
        # triples of the scalar value, its trace bits and a shared dirty cell.
        self._memo = None
        self._cells = []
        self._dirty = set()
        self._losses = self._pause = self._pressure = 0
        self._bits = 0
        self._hot = None

    def _direct(self, q):
        # Direct mode shares work within one unchanged input state only.
        value = self._memo[q]
        if value is ...:
            value = self._compute(q, self._get, self._direct)
            self._memo[q] = value
        return value

    def _read(self, i):
        self._bits |= 1 << (i % _INPUT_BITS)
        return self._data[i]

    def _fill(self, q):
        # Isolate the child's trace. Its caller merges the complete result.
        self._fresh += 1
        outer = self._bits
        self._bits = 0
        value = self._compute(q, self._read, self._ask)
        bits = self._bits | (1 << (self._offset + q % _QUESTION_BITS))
        self._bits = outer
        if self._common:
            self._common &= bits
        record = self._memo[q] = [value, bits, self._cells[-1]]
        return record

    def _ask(self, q):
        entry = self._memo[q]
        if entry is ... or entry[1] & entry[2][0]:
            entry = self._fill(q)
        else:
            entry[2] = self._cells[-1]
        self._bits |= entry[1]  # essential even when the child was cached
        return entry[0]

    def _worth_learning(self, requests):
        if len(requests) >= 8:
            return True
        memo = self._memo
        if memo is None:
            return False
        return ((type(memo) is _Sparse and len(memo) >= 12)
                or any(memo[q] is not ... for q in requests))

    def _advance(self, requests):
        """Choose the mode. Measure reuse only across a tracked transition."""
        changed = len(self._dirty)
        cells = self._cells
        if changed and 4 * changed >= 3 * len(self._data):
            cells.clear()
            self._losses = self._pause = 0
        elif cells:
            delta = 0
            for i in self._dirty:
                delta |= 1 << (i % _INPUT_BITS)
            # No dependency observed during this tracking period was touched.
            if not (self._used & delta):
                self._losses = 0
                return False

            shared = self._common & delta
            if shared or (self._losses >= 2 and 3 * changed >= self._pressure):
                # A hit in the intersection invalidates every tracked entry.
                self._hot = next(iter(self._dirty)) if shared and changed == 1 else None
                self._pressure = changed
                self._pause = _PAUSE
                self._losses = 0
                cells.clear()
            else:
                # Each cell holds all input changes since its entries were
                # validated. Mark a retiring cell unsafe before unlinking it.
                if len(cells) == _CELLS:
                    cells.pop(0)[0] = self._all_inputs
                for cell in cells:
                    cell[0] |= delta
                cells.append([0])
                return True
        elif (self._pause and 3 * changed >= self._pressure
              and (self._hot is None or self._hot in self._dirty)):
            self._pause -= 1
        elif self._worth_learning(requests):
            self._pause = 0
            self._hot = None
            self._used = 0
            self._common = self._all_inputs
            cells.append([0])

        # Both kinds of switch start empty. An untracked value can never
        # supply a child answer to a tracked computation.
        if self._count <= 64 + 32 * len(requests):
            self._memo = [...] * self._count
        else:
            self._memo = _Sparse()
        return False

    def apply(self, edits, requests):
        dirty = self._dirty
        data = self._data
        for i, value in edits.items():
            old = data[i]
            if value is old or (type(old) is type(value) and old == value):
                continue
            data[i] = value
            dirty.add(i)
        if not requests:
            return ()

        pressure = len(dirty)
        measure = False
        if dirty or self._memo is None:
            measure = self._advance(requests)
            dirty.clear()
        if not self._cells:
            return tuple(map(self._direct, requests))

        self._fresh = 0
        memo = self._memo
        now = self._cells[-1]
        visited = 0
        answers = []
        for q in requests:
            item = memo[q]
            if item is not ... and item[2] is now:
                answers.append(item[0])
                continue
            if item is ... or item[1] & item[2][0]:
                item = self._fill(q)
                self._used |= item[1]  # includes every newly reached child
            else:
                item[2] = now
            visited += 1
            answers.append(item[0])

        if measure:
            # First visits at the top level give a lower bound on direct work.
            # Only form the full union if it could change the decision.
            self._pressure = pressure
            demand = visited
            if 3 * self._fresh > visited:
                seen = 0
                for q in requests:
                    seen |= memo[q][1]
                demand = max(visited, (seen >> self._offset).bit_count())
            self._losses = self._losses + 1 if 3 * self._fresh > demand else 0
        return tuple(answers)


def make(initial, count, compute):
    """Create an independent evaluator with no advance request information."""
    return _Engine(initial, count, compute)
