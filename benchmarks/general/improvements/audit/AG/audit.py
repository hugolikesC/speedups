"""Differential checks for ordered views and a dynamic read-set guard."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys


def _load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _reference(job):
    """Fresh values at every step, even for a repeated write."""
    kind, initial, views, edits = job
    records = list(initial)

    def evaluate(view):
        if kind == 'keypad':
            state = 0
            for symbol in view:
                state = records[(state << 2) | symbol]
            return state
        if kind == 'basket':
            answer = 0
            for item, qty in view:
                price, promotion = records[item]
                minimum, percent = records[promotion]
                gross = qty * price
                discount = divmod(gross * percent, 100)[0] if qty >= minimum else 0
                answer += gross - discount
            return answer
        if kind == 'height':
            x, rx = divmod(view[0], 4)
            y, ry = divmod(view[1], 4)
            weighted = sum(
                wx * wy * records[1 + (y + dy) * records[0] + x + dx]
                for dx, wx in enumerate((4 - rx, rx))
                for dy, wy in enumerate((4 - ry, ry)))
            integer, fraction = divmod(weighted, 16)
            return integer + int(fraction >= 8)
        raise ValueError(kind)

    def snapshot():
        return tuple(evaluate(view) for view in views)

    history = [snapshot()]
    for slot, value in edits:
        records[slot] = value
        history.append(snapshot())
    return tuple(history)


def _guarded(job):
    """Independent keypad demo. Rebuild the whole read set on a live write."""
    _, initial, views, edits = job
    records = list(initial)
    live = set()
    rebuilds = checks = skipped = 0

    def rebuild():
        nonlocal rebuilds
        rebuilds += 1
        live.clear()
        answers = []
        for keys in views:
            state = 0
            for key in keys:
                address = 4 * state + key
                live.add(address)
                state = records[address]
            answers.append(state)
        return tuple(answers)

    current = rebuild()
    history = [current]
    for slot, value in edits:
        if records[slot] != value:
            records[slot] = value
            checks += 1
            if slot in live:
                current = rebuild()
            else:
                skipped += 1
        history.append(current)
    return tuple(history), (rebuilds, checks, skipped)


def _verify(label, method, result, expected):
    def fail(reason):
        raise AssertionError((label, method, reason))

    if type(result) is not tuple or len(result) != len(expected):
        fail('history type or length')
    for i, (row, wanted) in enumerate(zip(result, expected)):
        if type(row) is not tuple or len(row) != len(wanted):
            fail(('snapshot type or length', i))
        for j, (actual, value) in enumerate(zip(row, wanted)):
            if type(actual) is not int or actual != value:
                fail(('edit count', i, 'view', j, 'actual', actual, 'expected', value))


def _all_machines():
    views = tuple(bytes(keys) for size in range(3)
                  for keys in product(range(4), repeat=size))
    views += (b'', bytes(9), bytes([3, 1, 3, 1]), bytes(9), b'')
    for initial in product((0, 1), repeat=8):
        flips = tuple((i, 1 - state) for i, state in enumerate(initial))
        undo = tuple(reversed(tuple(enumerate(initial))))
        edits = flips + (flips[-1],) + undo
        yield 'keypad', initial, views, edits


def _collision_job(control):
    # Every write is effective. The prefix rearrangement only changes first
    # occurrence order. All nonempty views have even length.
    views = (b'', bytes(256), bytes(2), bytes(510), b'', bytes(256))
    reset = ((0, 1), (0, 0))
    first = ((1, 1),)
    prefix = (first + reset if control else reset + first)
    prefix += tuple((slot, 1) for slot in range(2, 255))
    burst = tuple((256, 1 + i % 2) for i in range(32))
    # After the burst, the second key must see the latest replacement.
    tail = ((0, 64), (256, 1), (0, 0), (256, 0))
    return 'keypad', (0,) * 260, views, prefix + burst + tail


def _burst_model(job):
    """Count the target's tag search calls for the stationary middle block."""
    _, initial, views, edits = job
    ordered = dict.fromkeys(slot for slot, _ in edits)
    codes = {slot: 1 + i % 255 for i, slot in enumerate(ordered)}
    records = list(initial)
    offset = next(i for i, (slot, _) in enumerate(edits) if slot == 256)
    for slot, value in edits[:offset]:
        assert records[slot] != value
        records[slot] = value
    assert records[0] == 0 and all(not any(keys) for keys in views)
    length = sum(map(len, views))
    tags = bytes([codes[0]]) * length
    calls = candidates = writes = 0
    for slot, value in edits[offset:]:
        if slot != 256:
            break
        assert records[slot] != value
        records[slot] = value
        writes += 1
        cursor = 0
        while True:
            calls += 1
            hit = tags.find(codes[slot], cursor)
            if hit < 0:
                break
            candidates += 1
            cursor = hit + 1
    assert calls == writes + candidates
    return length, writes, calls, candidates


def _other_jobs():
    yield 'no views', ('keypad', (0,) * 4, (), ((0, 0),))
    yield 'no trace', ('keypad', (0,) * 260, (b'', b''), ((7, 64), (7, 0)))
    yield 'no table', ('basket', (), ((), ()), ())
    yield 'no writes', ('keypad', (0,) * 4, (b'', bytes(range(4)), b''), ())
    # Both old and new routes finish in zero. Only the next edit reveals
    # whether the dependency on address 4 was recorded despite equal output.
    yield 'silent reroute', ('keypad', (0,) * 8, (bytes(2), b'', bytes(2)),
                             ((0, 1), (4, 1), (4, 1), (0, 0), (4, 0)))

    ceiling = ((1 << 30) - 1) // 100
    for gross in (ceiling, ceiling + 1):
        records = ((1, 0), (gross, 0), (1, 0), (19, 0))
        views = ((), ((1, 1),), ((2, 1), (2, 1)), ((3, 3), (3, 4)), ((1, 1),))
        edits = tuple((0, (1, (37 * i) % 101)) for i in range(101))
        edits += ((0, (2, 50)), (0, (2, 30)), (0, (1, 50)), (0, (1, 100)))
        yield f'gross {gross}', ('basket', records, views, edits)
    yield 'moving rules', (
        'basket', ((1, 25), (3, 17), (4, 50), (23, 0), (17, 0)),
        (((3, 3), (3, 3)), (), ((3, 4), (4, 1)), ((4, 1),)),
        ((3, (24, 1)), (1, (2, 66)), (0, (1, 1)), (3, (24, 2)),
         (1, (2, 99)), (4, (17, 1)), (1, (2, 23)), (3, (23, 0))))
    grid = (3,) + tuple(range(-6, 6))
    points = tuple(product(range(8), repeat=2)) + ((2, 0), (2, 0))
    edits = ((1, -5), (1, -6), (0, 4), (9, -500), (0, 4), (0, 3),
             (12, 9), (0, 4), (12, 10), (11, 1 << 72))
    yield 'stride and signed ties', ('height', grid, points, edits)


def main(trial_path, improved_path):
    trial = _load('original', trial_path)
    candidate = _load('candidate', improved_path)
    retained = []
    jobs = snapshots = values = 0

    def check(label, job):
        nonlocal jobs, snapshots, values
        reference = _reference(job)
        jobs += 1
        snapshots += len(reference)
        values += sum(map(len, reference))
        for name, function in (('direct', trial.direct), ('improved', candidate.improved)):
            result = function(job)
            _verify(label, name, result, reference)
            retained.append((label, name, result, reference))
        if job[0] == 'keypad':
            demo, work = _guarded(job)
            _verify(label, 'guarded', demo, reference)
            retained.append((label, 'guarded', demo, reference))
            return reference, work

    for i, job in enumerate(_all_machines()):
        check(f'two states {i}', job)
    for label, job in _other_jobs():
        check(label, job)
    histories = []
    for control in (False, True):
        label = 'permuted' if control else 'aliased'
        job = _collision_job(control)
        history, work = check(label, job)
        histories.append(history)
        assert tuple(row[2] for row in history[-5:]) == (0, 2, 1, 0, 0)
        print(label, 'keys, burst writes, modeled searches, false hits', _burst_model(job))
        print(label, 'whole job guard builds, checks, skips', work)
    _verify('prefix permutation', 'metamorphic', histories[0], histories[1])
    for label, method, result, reference in retained:
        _verify(label, method + ' retained', result, reference)
    print('PASS', jobs, 'jobs,', snapshots, 'snapshots,', values, 'ordered values per target')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('usage: audit.py TRIAL_FILE IMPROVED_FILE')
    main(*sys.argv[1:])
