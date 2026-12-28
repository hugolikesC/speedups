"""Ordered rules with demand-driven, block-local groups of failed checks."""

from dataclasses import dataclass


_WIDTH = 32


@dataclass
class Counts:
    calls: int = 0       # calls to the supplied predicate
    reads: int = 0       # predicate requests, including memo hits
    rows: int = 0        # occurrences examined
    actions: int = 0
    blocks: int = 0      # blocks entered during evaluation
    picks: int = 0       # lowest live bit selections
    clears: int = 0      # group mask applications
    added: int = 0       # witness registrations
    removed: int = 0     # individual witness evictions
    slots: int = 0       # witness tuple slots initialized
    packed: int = 0      # occurrence slots in fresh blocks
    directory: int = 0   # block inspections for splice endpoints
    retired: int = 0     # old occurrence slots covered by each splice
    shifted: int = 0     # suffix block references changing list index


def _reader(record, test, counts, memoize):
    memo = {}

    def read(key):
        counts.reads += 1
        if memoize and key in memo:
            return memo[key]
        counts.calls += 1
        answer = test(record, key)
        if memoize:
            memo[key] = answer
        return answer

    return read


def direct(rows, record, test, step, state, counts, memoize=False):
    """Flat left-to-right interpreter. Optionally share answers per call."""
    read = _reader(record, test, counts, memoize)
    trace = []
    for pos, (guard, action) in enumerate(rows):
        counts.rows += 1
        for key in guard:
            if not read(key):
                break
        else:
            counts.actions += 1
            state, stop = step(state, action, pos)
            trace.append((pos, action, state))
            if stop:
                return state, tuple(trace), pos
    return state, tuple(trace), None


class _Block:
    def __init__(self, rows):
        self.rows = rows
        self.armed = False
        self.hints = None
        self.groups = {}

    def matches(self, read, counts, group):
        counts.blocks += 1
        if not self.armed:
            # No training on one-shot blocks or on a stream of all passes.
            for i, (guard, action) in enumerate(self.rows):
                counts.rows += 1
                for key in guard:
                    if not read(key):
                        self.armed = True
                        break
                else:
                    yield i, action
            return

        if self.hints is None:
            counts.slots += len(self.rows)
            self.hints = [()] * len(self.rows)
        live = (1 << len(self.rows)) - 1
        while live:
            counts.picks += 1
            counts.rows += 1
            bit = live & -live
            i = bit.bit_length() - 1
            guard, action = self.rows[i]
            pair = self.hints[i]
            for key in pair:
                if not read(key):
                    break
            else:
                # Repeated successful probes here cost only memo reads.
                for key in guard:
                    if not read(key):
                        self._learn(i, bit, key, pair, counts, group)
                        break
                else:
                    live ^= bit
                    yield i, action
                    continue
            if group:
                counts.clears += 1
                live &= ~self.groups[key]
            else:
                live ^= bit

    def _learn(self, i, bit, key, pair, counts, group):
        # A new failure cannot equal a hint that just passed on this record.
        if len(pair) == 2:
            counts.removed += 1
            if group:
                old = pair[1]
                self.groups[old] ^= bit
                if not self.groups[old]:
                    del self.groups[old]
        counts.added += 1
        self.hints[i] = (key,) + pair[:1]
        if group:
            self.groups[key] = self.groups.get(key, 0) | bit


def _pack(rows, counts):
    counts.packed += len(rows)
    n = (len(rows) + _WIDTH - 1) // _WIDTH
    return [_Block(rows[i * len(rows) // n:(i + 1) * len(rows) // n])
            for i in range(n)]


class Program:
    """One mutable ordering of immutable rules. Set group=False for ablation."""

    def __init__(self, rows, counts, group=True):
        self._counts = counts
        self._group = group
        self._blocks = _pack(rows, counts)

    def _locate(self, pos):
        for i, block in enumerate(self._blocks):
            self._counts.directory += 1
            if pos <= len(block.rows):
                return i, pos
            pos -= len(block.rows)
        raise IndexError(pos)

    def splice(self, pos, remove, insert):
        """Replace [pos, pos+remove) by a tuple of rules."""
        if not self._blocks:
            self._blocks = _pack(insert, self._counts)
            return
        i, a = self._locate(pos)
        j, b = self._locate(pos + remove) if remove else (i, a)
        left = self._blocks[i].rows[:a]
        right = self._blocks[j].rows[b:]
        replacement = _pack(left + insert + right, self._counts)
        self._counts.retired += len(left) + remove + len(right)
        if len(replacement) != j + 1 - i:
            self._counts.shifted += len(self._blocks) - j - 1
        self._blocks[i:j+1] = replacement

    def apply(self, record, test, step, state):
        read = _reader(record, test, self._counts, True)
        base = 0
        trace = []
        for block in self._blocks:
            for i, action in block.matches(read, self._counts, self._group):
                pos = base + i
                self._counts.actions += 1
                state, stop = step(state, action, pos)
                trace.append((pos, action, state))
                if stop:
                    return state, tuple(trace), pos
            base += len(block.rows)
        return state, tuple(trace), None


def _test(failed, key):
    return key not in failed


def _step(value, action, pos):
    scale, offset, stop = action
    return (scale * value + offset + pos) % 1009, stop


def _compare(name, rows, stream):
    raw, memo, hints, grouped = (Counts() for _ in range(4))
    single = Program(rows, hints, group=False)
    together = Program(rows, grouped)
    requests = edits = flat = 0
    for edit, record in stream:
        if edit is not None:
            pos, remove, insert = edit
            rows = rows[:pos] + insert + rows[pos + remove:]
            flat += len(rows)
            edits += 1
            single.splice(*edit)
            together.splice(*edit)
        args = record, _test, _step, requests
        answer = direct(rows, *args, raw)
        results = direct(rows, *args, memo, True), single.apply(*args), together.apply(*args)
        if any(result != answer for result in results):
            raise AssertionError((name, requests, answer, results))
        requests += 1

    print(name, 'requests', requests, 'edits', edits, 'new flat lengths', flat)
    for method, c in zip(('direct', 'memo', 'pair', 'groups'), (raw, memo, hints, grouped)):
        print(method, c)


def demo():
    # Every test has the same marginal failure rate. The failing column
    # advances after six records. Even within a row no two keys coincide.
    local = tuple((tuple(range(8*i, 8*i+8)), (2, i, False)) for i in range(96))
    _compare('drift', local, ((None, frozenset(8*i + (i + t//6) % 8 for i in range(96)))
                              for t in range(48)))

    # Four interleaved groups. Each has two possible shared reasons to fail.
    rows = tuple((tuple(range(10 + 6*i, 16 + 6*i)) + (i % 4, 4 + i % 4),
                  (2, i, False)) for i in range(96))
    phases = (frozenset(range(4)), frozenset(range(4, 8)))
    _compare('alternating', rows, ((None, phases[t % 2]) for t in range(48)))

    # A shared failure can suppress even the private hints on later rows.
    overlap = tuple(((i + 4, i % 4), (2, i, False)) for i in range(96))
    private = frozenset(range(4, 100))
    _compare('overlap', overlap, ((None, private if t and t % 2 == 0 else phases[0])
                                  for t in range(48)))

    # Shift the suffix on each edit. Some occurrences now pass and one stops.
    passing = ((), (3, 5, False))
    stop = ((8,), (1, 7, True))
    mixed = (passing,) + rows[:64] + (passing, stop) + rows[64:93]
    insert = (0, 0, (passing,))
    delete = (0, 1, ())
    _compare('edits', mixed, (((insert, delete)[t % 2],
                               frozenset(k for k in range(9) if (k + t) % 4))
                              for t in range(48)))

    _compare('all-pass', rows, ((None, frozenset()) for _ in range(48)))
    _compare('reversal', rows, ((None, phases[t % 2] if t < 3 else frozenset())
                                for t in range(48)))
    unique = tuple(((3*i, 3*i+1, 3*i+2), (1, i, False)) for i in range(96))
    _compare('rotation', unique, ((None, frozenset(range(t % 3, 288, 3)))
                                  for t in range(48)))
    _compare('churn', unique[:16], (((0, 1, (unique[t],)), frozenset(range(0, 288, 3)))
                                    for t in range(48)))


if __name__ == '__main__':
    demo()
