"""Independent direct, validate-on-demand, budgeted stamp and repair policies."""

from dataclasses import dataclass
from itertools import product


@dataclass
class Count:
    reads: int = 0
    extra: int = 0
    hits: int = 0
    trials: int = 0
    marks: int = 0
    overflow: int = 0
    probes: int = 0
    invalid: int = 0
    expired: int = 0
    peak: int = 0
    retired: int = 0
    retained: int = 0
    credit: int = 0


class View:
    """One metered reader. On a trial, record actual source accesses."""
    def __init__(self, cells, counts):
        self.cells = cells
        self.c = counts
        self.table = None

    def __getitem__(self, i):
        value = self.cells[i]
        self.c.reads += 1
        if self.table is not None:
            if self.room == 0:
                self.table = None
                self.c.overflow += 1
            else:
                if self.room is not None:
                    self.room -= 1
                self.c.marks += 1
                if self.mod:
                    self.table[i % self.mod] = self.token
                else:
                    self.table[i] = value
        return value


def run_queue(values, run, effort, events, mode, reference=None):
    """Each event is (query_key,) or (address, new_value). No lookahead."""
    assert mode in ('direct', 'validate', 'stamp', 'exact', 'repair')
    budget = mode in ('stamp', 'exact', 'repair')
    mod = 256 if mode == 'stamp' else len(values) if mode == 'exact' else 0
    cells = list(values)
    c = Count()
    view = View(cells, c)
    view.mod = mod
    saved, table = [], {}
    previous = answer = token = None
    live = touched = False
    wrong = cost = 0
    per_query = []
    for event in events:
        if len(event) == 2:
            i, value = event
            if mode == 'validate':
                touched = True
            elif live:
                # Repair reserves for a possible old-value read as well.
                if c.credit < (8 if mode == 'repair' else 4):
                    c.expired += 1
                    live, answer = False, None
                else:
                    c.credit -= 4
                    c.probes += 1
                    if mod:
                        if table.get(i % mod) is token:
                            c.invalid += 1
                            live, answer = False, None
                    else:
                        original = table.get(i)
                        if original is not None:  # cells are integers
                            c.credit -= 4
                            c.extra += 1
                            wrong += (value != original) - (cells[i] != original)
            cells[i] = value
            continue

        key, = event
        same = previous == key
        hit = live and same and wrong == 0
        if mode == 'validate' and hit and touched:
            for i, original in table.items():
                c.extra += 1
                if cells[i] != original:
                    hit = False
                    break
        touched = False
        before = c.reads
        if hit:
            c.hits += 1
        else:
            live = False
            answer = None
            wrong = 0
            if not mod and table:
                c.retired += len(table)
                table.clear()
            room = c.credit // 4 - 2
            trial = mode == 'validate' or (budget and same and 8 <= cost <= room)
            if trial:
                c.trials += 1
                token = view.token = object() if mod else None
                view.room = room if budget else None
                view.table = table
            marks, overflow = c.marks, c.overflow
            answer = run(view, key)
            if trial:
                live = view.table is not None
                view.table = None
                c.peak = max(c.peak, len(table))
                if budget:
                    c.credit -= 4 * (1 + c.marks - marks + c.overflow - overflow)
            previous = key
            if budget:
                cost = effort(key, answer)
        if budget:
            assert c.credit >= 0
            c.credit = min(512, c.credit + cost)
        saved.append(answer)
        per_query.append(c.reads - before)
        if reference is not None:
            j = len(saved) - 1
            assert answer == reference[0][j] and type(answer) is type(reference[0][j])
            assert per_query[j] == (0 if hit else reference[2][j])
            if budget:
                assert 0 <= cost <= reference[2][j]
    c.retained = len(table)
    return tuple(saved), tuple(cells), tuple(per_query), c


def routes(legs, period=256):
    """Replay timed conveyor stops. Successors and leg times are editable."""
    values = tuple(x for i in range(256) for x in ((i + 1) % period, 1 + i % 7))

    def journey(view, station):
        stops = []
        elapsed = 0
        for _ in range(legs):
            elapsed += view[2 * station + 1]
            station = view[2 * station]
            stops.append((station, elapsed))
        return tuple(stops)

    return values, journey, lambda key, answer: 2 * len(answer)


def cases():
    route = routes(48)
    for name, address in (('quiet', 401), ('alias', 257)):
        yield name, route, [e for t in range(64) for e in ((address, 100 + t), (0,))]
    # Change the final successor, the last distinct address read.
    yield 'late', route, [e for t in range(64) for e in ((94, 48 + t % 2), (0,))]
    undo = [e for t in range(64) for e in ((0, 100 + t), (0, 1), (0,))]
    yield 'undo', route, undo
    visible = [e for t in range(32) for e in ((0, 100 + t), (0,), (0, 1), (0,))]
    yield 'visible', route, visible
    mixed = []
    for t in range(64):
        mixed.extend(((0, 100 + t), (0, 1), (257, 120 + t)))
        if t % 16 == 0:
            mixed.append((1, 10 + t))
        mixed.append((0,))
    yield 'mixed', route, mixed
    yield 'cycle', routes(96, 3), [e for t in range(64) for e in ((401, t), (0,))]
    yield 'storm', route, [(0,)] * 6 + [(401, t) for t in range(512)] + [(0,)]
    yield 'switch', route, [(t % 2,) for t in range(64)]
    yield 'low', (route[0], route[1], lambda k, ans: 8), [(0,)] * 64


def verify(args, events):
    direct = run_queue(*args, events, 'direct')
    results = {'direct': direct[3]}
    for mode in ('validate', 'stamp', 'exact', 'repair'):
        answers, cells, _, c = run_queue(*args, events, mode, direct)
        # The engine and trial reader are gone. Inspect every saved reply again.
        assert (answers, cells) == direct[:2]
        if mode != 'validate':
            paid = c.trials + c.marks + c.overflow + c.probes + c.extra
            assert 4 * paid + c.credit <= direct[3].reads
        results[mode] = c
    return results


def stress():
    def nested(v, key):
        if v[0]:
            return None
        return tuple(v[v[1]] for _ in range(4 + key))

    args = ((0, 2, 9, 7), nested, lambda k, a: 1 if a is None else 1 + 2 * len(a))
    choices = ((0,), (1,), (0, 1), (0, 0), (1, 3), (1, 2), (2, 4), (2, 9))
    for tail in product(choices, repeat=4):
        verify(args, ((0,),) * 6 + tail + ((0,),))
    # A larger branch during a trial cannot publish a partial certificate.
    def jump(v, key):
        return tuple(v[v[1]] for _ in range(v[0]))

    data = ((4, 2, 7), jump, lambda k, a: 1 + 2 * len(a))
    events = ((0,),) * 5 + ((0, 28), (0,), (2, 99), (0,))
    for mode, c in verify(data, events).items():
        if mode in ('stamp', 'exact', 'repair'):
            assert c.overflow == 1


def main():
    print('case Q W mode run_reads extra hits trials marks overflow probes invalid '
          'expired peak retired retained credit')
    for name, args, events in cases():
        q = sum(len(e) == 1 for e in events)
        for mode, c in verify(args, events).items():
            print(name, q, len(events) - q, mode, *vars(c).values())
    stress()
    print('checks passed')


if __name__ == '__main__':
    main()
