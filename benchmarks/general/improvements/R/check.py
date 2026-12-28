"""Check every ordered byte string with an independent scalar evaluator."""

from importlib.util import module_from_spec, spec_from_file_location
import sys

import improved as candidate


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def scalar(kind, source, ops):
    result = bytearray(source)
    if kind == 'keys':
        for a, b in ops:
            for j, x in enumerate(result):
                if x == a:
                    result[j] = b
                elif x == b:
                    result[j] = a
    elif kind == 'stock':
        for change in ops:
            for j, x in enumerate(result):
                x += change
                result[j] = 0 if x < 0 else 255 if x > 255 else x
    else:
        for a, b in ops:
            for j, x in enumerate(result):
                if x & (1 << a):
                    result[j] = x ^ (1 << b)
    return bytes(result)


def oracle(job):
    kind, source, initial, edits = job
    ops = list(initial)
    snapshots = [scalar(kind, source, ops)]
    for i, new in edits:
        ops[i] = new
        snapshots.append(scalar(kind, source, ops))
    return tuple(snapshots)


def verify(case, name, answer, expected):
    if type(answer) is not tuple or len(answer) != len(expected):
        raise AssertionError((case, name, 'bad reply type or length'))
    for version, (actual, correct) in enumerate(zip(answer, expected)):
        if type(actual) is not bytes or actual != correct:
            raise AssertionError((case, name, version, actual, correct))


def choices(kind):
    if kind == 'keys':
        return (b'AB', b'BC', b'AC', b'BA', b'AA', bytes((255, 0)), b'AC')
    if kind == 'stock':
        return (1, -3, 5, 0, -2, 3, -4)
    return ((0, 7), (7, 0), (3, 6), (1, 2), (2, 3), (6, 1), (1, 1))


def scattered(kind, n, sites):
    values = choices(kind)
    ops = [values[i % len(values)] for i in range(n)]
    initial = tuple(ops)
    edits = []
    for j, i in enumerate(sites):
        new = values[j % len(values)]
        if new == ops[i]:
            new = values[(j + 1) % len(values)]
        edits.append((i, new))
        ops[i] = new
    return kind, b'ABC\0\x01\xfe\xff\x44\x7f\x80', initial, tuple(edits)


def examples():
    for kind in ('keys', 'stock', 'layers'):
        a, b, c, d, e, f, g = choices(kind)
        yield 'empty', (kind, b'ABC', (), ())
        yield 'blank', (kind, b'', (a, b), ((1, c), (0, d), (0, d)))
        yield 'singleton', (kind, bytes(range(255)), (a,), tuple((0, v) for v in (a, b, c, d, e, f, g, a)))
        yield 'read-only', (kind, b'ABC', (a, b, c), ())
        yield 'revisit', (kind, bytes(range(256)) * 4, (a,), ((0, b), (0, a)) * 10)
        for size in (1, 256, 257, 553):
            source = (bytes(range(256)) * 3)[:size]
            commands = (a, b, c, d, e, f, g, a, c)
            motion = (0, 8, 3, 6, 7, 6, 5, 4, 4, 3, 3, 2, 4, 5, 8, 7, 8, 0)
            edits = tuple((i, choices(kind)[k % 7]) for k, i in enumerate(motion))
            yield 'oscillate-' + str(size), (kind, source, commands, edits)
        # Three repeatedly modified, widely separated positions. Then split
        # gaps in rising, falling and zigzag order, interleaving old sites.
        sites = (0, 63, 126) * 16
        yield 'three-sites', scattered(kind, 127, sites)
        moves = sites[:21] + tuple(range(1, 32)) + tuple(range(125, 95, -1))
        moves += (95, 91, 93, 53, 55, 54, 50, 33, 62, 63, 126, 0, 32, 15, 70, 32)
        yield 'split-gaps', scattered(kind, 127, moves)
        _, _, commands, edits = scattered(kind, 43, (0, 21, 42) * 5 + (9, 37, 41, 0, 1))
        yield 'long-scatter', (kind, bytes(range(256)) + b'X', commands, edits)
    yield 'barrier', ('stock', b'\0z\xff', (255, -255, 0, 144, 143, -5, 2),
                      ((0, -99), (2, -1), (3, -145), (4, 0), (0, 20), (1, -1),
                       (6, -255), (2, 255), (6, 0), (2, 0)))
    yield 'constant-tail', ('stock', b'A' * 277, (5,) * 41 + (-255, 7, 1),
                            ((38, 9), (39, -7), (0, -99), (40, 99), (41, -3),
                             (2, 2), (41, 255), (0, 255), (42, 255), (41, 2)))
    # After migration the constant near the middle hides multiple changes
    # to the same leaf head. Splitting the tail must expose the latest head.
    yield 'reveal-stock', ('stock', bytes(range(256)), (0,) * 16 + (-255,) + (0,) * 16,
                           ((32, -1), (0, 1), (0, 7), (0, 9),
                            (32, 4), (8, 3), (0, 11), (16, -2), (8, 6)))
    clear = ((7, 7),) * 16 + ((2, 2),) + ((7, 7),) * 16
    yield 'reveal-layer', ('layers', bytes(range(256)), clear,
                           ((32, (2, 6)), (0, (0, 2)), (0, (3, 2)),
                            (0, (4, 2)), (9, (0, 2)), (16, (1, 3)), (0, (7, 7))))
    yield 'zero-columns', ('layers', bytes(range(256)), tuple((i, i) for i in range(8)),
                           ((2, (5, 4)), (0, (0, 0)), (4, (7, 1)), (2, (2, 2)),
                            (7, (1, 1)), (6, (7, 7)), (3, (3, 0))))
    yield 'overlap', ('keys', b'ABC', (b'AB', b'BC'),
                      ((0, b'AC'), (1, b'CB'), (1, b'CC'), (1, b'AB'),
                       (0, b'AB'), (0, b'BA'), (1, b'AA'), (0, b'AA')))


def check_ranges():
    alphabet = bytes(range(256))
    checked = 0
    for kind in ('stock', 'keys', 'layers'):
        commands = choices(kind) * 2 + choices(kind)[:3]
        if kind == 'stock':
            commands = (-255, 9, -1) + commands + (255, -250)
        index = candidate._index(kind, commands, alphabet)
        for start in range(len(commands) + 1):
            for stop in range(start, len(commands) + 1):
                verify((kind, start, stop), 'range', (index(start, stop),),
                       (scalar(kind, alphabet, commands[start:stop]),))
                checked += 1
    return checked


def main(original, challenge):
    trial = load('original', original)
    rival = load('challenge', challenge)
    methods = (trial.direct, trial.strong, trial.optimized, rival.competitor, candidate.improved)
    jobs = [(str(seed) + '-' + key, job) for seed in (1, 2)
            for key, job in trial.cases(seed).items()]
    jobs.extend(examples())
    checked = versions = 0
    for label, job in jobs:
        expected = oracle(job)
        lengths = [len(job[3])]
        if label in ('three-sites', 'split-gaps'):
            lengths += [1, 7, 15, len(job[3]) - 1]
        for k in lengths:
            case = (label, job[0], k)
            payload = job[:3] + (job[3][:k],)
            for method in methods:
                reply = method(payload)
                verify(case, method.__name__, reply, expected[:k+1])
                if label == 'revisit' and method is candidate.improved:
                    if any(value is not reply[j % 2] for j, value in enumerate(reply)):
                        raise AssertionError((case, 'expected immutable snapshot sharing'))
            checked += 1
            versions += k + 1
    print(len(jobs), 'full jobs including eight visible cases')
    print(checked, 'runs per method including prefixes,', versions, 'ordered replies per method')
    print(check_ranges(), 'frozen ranges checked over the full byte domain')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('Pass the trusted original and challenge Python files, in order.')
    main(*sys.argv[1:])
