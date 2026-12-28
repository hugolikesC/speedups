"""Independent ordered-guard comparison. Optional Program / Counts injection."""

from collections import Counter
from random import Random


def discount(cents, action, position):
    percent, fixed, floor = action
    cents = max(0, cents * (100 - percent) // 100 - fixed)
    return cents, cents <= floor


def oracle(rows, failed, cents):
    trace = []
    for pos, (guard, action) in enumerate(rows):
        if all(key not in failed for key in guard):
            cents, stop = discount(cents, action, pos)
            trace.append((pos, action, cents))
            if stop:
                return cents, tuple(trace), pos
    return cents, tuple(trace), None


class Scan:
    """Flat memo, shared-first memo, or shared-first with exact coverage."""

    def __init__(self, rows, mode):
        self.rows = list(rows)
        self.counts = Counter(packed=len(rows))
        self.mode = mode
        self.compiled = None
        self.arm = mode in ('eager', 'covered')

    def splice(self, pos, remove, insert):
        c = self.counts
        if len(insert) != remove:
            c['shifted'] += len(self.rows) - pos - remove
        c['packed'] += len(insert)
        c['retired'] += remove
        self.rows[pos:pos + remove] = insert
        if self.compiled is not None:
            c['drop_blocks'] += len(self.compiled)
        self.compiled = None
        self.arm = self.mode in ('eager', 'covered')

    def _compile(self):
        c = self.counts
        blocks = []
        for base in range(0, len(self.rows), 32):
            rows = self.rows[base:base + 32]
            c['compiled'] += len(rows)
            support = Counter()
            for guard, _ in rows:
                c['terms'] += len(guard)
                unique = set(guard)
                c['tallies'] += len(unique)
                support.update(unique)
            c['support'] += len(support)
            ordered, masks = [], {}
            for i, (guard, action) in enumerate(rows):
                common, rest = [], []
                c['terms'] += len(guard)
                for key in guard:
                    if support[key] > 1:
                        common.append(key)
                        if self.mode in ('indexed', 'covered'):
                            masks[key] = masks.get(key, 0) | (1 << i)
                            c['links'] += 1
                    else:
                        rest.append(key)
                common.extend(rest)
                c['moves'] += len(guard) + len(rest)
                ordered.append((common, action))
            c['masks'] += len(masks)
            blocks.append((base, ordered, masks))
        self.compiled = blocks

    def apply(self, record, test, step, state):
        c = self.counts
        if self.arm and self.mode != 'memo' and self.compiled is None:
            self._compile()
        memo, trace = {}, []

        def failed(guard):
            for key in guard:
                c['reads'] += 1
                if key in memo:
                    passed = memo[key]
                else:
                    passed = memo[key] = test(record, key)
                    c['calls'] += 1
                if not passed:
                    self.arm = True
                    return key
            return None

        def matching():
            for base, rows, masks in self.compiled or [(0, self.rows, {})]:
                c['blocks'] += 1
                if not masks:
                    for i, (guard, action) in enumerate(rows):
                        c['rows'] += 1
                        if failed(guard) is None:
                            yield base + i, action
                    continue
                live = (1 << len(rows)) - 1
                while live:
                    bit = live & -live
                    i = bit.bit_length() - 1
                    c['picks'] += 1
                    c['rows'] += 1
                    guard, action = rows[i]
                    key = failed(guard)
                    if key is None:
                        live ^= bit
                        yield base + i, action
                    else:
                        c['clears'] += 1
                        live &= ~masks.get(key, bit)

        for pos, action in matching():
            c['actions'] += 1
            state, stop = step(state, action, pos)
            trace.append((pos, action, state))
            if stop:
                return state, tuple(trace), pos
        return state, tuple(trace), None


def cases():
    # Retail campaigns. Private requirements first, department availability last.
    rng = Random(1)
    rows = []
    for i in range(96):
        guard = tuple(range(20 + 4*i, 24 + 4*i)) + (i % 8,)
        rows.append((guard, (1 + i % 5, 3 * (i % 7), 5400 if i % 7 == 0 else 0)))
    rows[21] = rows[20]
    rows[35] = ((3, 3, 159), rows[35][1])
    rows[64] = ((), (2, 35, 0))
    rows = tuple(rows)
    carts = []
    for t in range(36):
        a = int(rng.random() * 8)
        b = (a + 1 + int(rng.random() * 7)) % 8
        absent = {key for key in range(8) if key != a and key != b}
        absent.update(k for k in range(20, 404) if rng.random() < 0.10)
        carts.append((None, frozenset(absent), 6400 + 250 * (t % 12)))
    yield 'carts', rows, carts

    # Three global constraints, four private checks, exceptions with real actions.
    cycle = tuple((tuple(range(20+4*i, 24+4*i)) + (8, 9, 10) if i % 16 else (), action)
                  for i, (_, action) in enumerate(rows))
    yield 'cycle', cycle, [(None, frozenset((8 + t % 3,)), 9000) for t in range(36)]

    # All shared keys pass. The rejecting private key stays local for nine calls.
    private = tuple((tuple(range(20+4*i, 24+4*i)) + (0, 1, 2), action)
                    for i, (_, action) in enumerate(rows))
    yield 'local', private, [
        (None, frozenset(20 + 4*i + (i + t//9) % 4 for i in range(96)), 9000)
        for t in range(36)]

    # A changed offer before every cart, including duplicate insertions at boundaries.
    edits = []
    for t, (_, absent, cents) in enumerate(carts):
        pos = (0, 31, 32, 64, 95, 16)[t % 6]
        add = (rows[(7*t + 3) % 96],) if t % 2 == 0 else ()
        edits.append(((pos, t % 2, add), absent, cents))
    yield 'edits', rows, edits


def compare(rows, stream, target=None):
    modes = ('memo', 'eager', 'covered', 'shared', 'indexed')
    methods = {name: Scan(rows, name) for name in modes}
    totals = {name: engine.counts for name, engine in methods.items()}
    if target:
        Program, Counts = target
        for name, flag in (('pair', False), ('groups', True)):
            totals[name] = Counts()
            methods[name] = Program(rows, totals[name], group=flag)

    saved = []
    for edit, failed, cents in stream:
        if edit is not None:
            i, remove, insert = edit
            rows = rows[:i] + insert + rows[i+remove:]
            for engine in methods.values():
                engine.splice(*edit)
        expected = oracle(rows, failed, cents)
        end = expected[2]
        allowed = {k for g, _ in (rows if end is None else rows[:end+1]) for k in g}
        replies = []
        probes = {}
        for name, engine in methods.items():
            seen = probes[name] = set()

            def test(record, key):
                assert key in allowed and key not in seen
                seen.add(key)
                return key not in record

            actual = engine.apply(failed, test, discount, cents)
            assert actual == expected, name
            replies.append(actual)
        assert probes['indexed'] <= probes['shared']
        assert probes['covered'] <= probes['eager']
        if target:
            assert probes['groups'] <= probes['pair']
            for field in ('added', 'removed', 'slots'):
                assert getattr(totals['groups'], field) == getattr(totals['pair'], field)
        saved.append((expected, replies))

    counts = {name: c if isinstance(c, Counter) else Counter(vars(c))
              for name, c in totals.items()}
    stops = sum(expected[2] is not None for expected, _ in saved)
    return counts, saved, stops


def run(target=None):
    for case, rows, stream in cases():
        counts, saved, stops = compare(rows, stream, target)
        assert all(reply == expected for expected, replies in saved for reply in replies)
        print(case, len(stream), 'stops', stops)
        for name, c in counts.items():
            print(name, {k: v for k, v in c.items() if v})

    # Force recompilation, shifted stops, full deletion and restoration.
    a = ((-3, -3), (4, 1, 0))
    b = ((), (0, 10, 0))
    stop = ((1,), (2, 7, 9000))
    rows = (a, b) * 16 + (stop,) + (a, b) * 17
    stream = []
    for edit in (None, (31, 2, (stop, stop, b)), (0, 68, ()), (0, 0, rows)):
        for bits in range(4):
            bad = frozenset(k for j, k in enumerate((-3, 1)) if bits & (1 << j))
            stream.append((edit if bits == 0 else None, bad, 8000))
    _, saved, _ = compare(rows, stream, target)
    assert all(reply == expected for expected, replies in saved for reply in replies)
    print('Verified complete traces, final states, stops and saved replies.')


if __name__ == '__main__':
    run()
