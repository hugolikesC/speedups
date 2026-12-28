"""Differential replay for the interleaved history benchmark."""

from random import Random

import trial


def shape(value, depth=0):
    if type(value) is tuple:
        assert depth < 12
        for item in value:
            shape(item, depth + 1)
    elif type(value) is int:
        assert value.bit_length() <= 256
    elif type(value) is str:
        assert value.isascii()
    else:
        assert value is None or type(value) in (bytes, bool)


def reference(payload):
    kind, initial, events, edits = payload
    versions = [events]
    for pos, remove, insert in edits:
        assert 0 <= pos <= pos + remove <= len(events)
        events = events[:pos] + insert + events[pos + remove:]
        versions.append(events)
    answer = []
    for tape in versions:
        state = list(initial)
        outputs = []
        for lane, arg in tape:
            assert 0 <= lane < len(state) <= 256
            old = state[lane]
            if kind == 'stock':
                if arg >= -old:
                    state[lane] += arg
            elif kind == 'paint':
                color, alpha = arg
                result = 0
                for shift in (16, 8, 0):
                    a, b = (old >> shift) & 255, (color >> shift) & 255
                    result = 256 * result + a + ((b - a) * alpha + 127) // 255
                state[lane] = result
            else:
                assert kind == 'schedule'
                release, duration = arg
                state[lane] = (old if old > release else release) + duration
            outputs.append(state[lane])
        answer.append((tuple(outputs), tuple(state)))
    return tuple(answer)


def check(payload):
    expected = reference(payload)
    saved = trial.optimized(payload)
    assert saved == expected
    assert trial.strong(payload) == expected
    assert trial.direct(payload) == expected
    assert trial.optimized(payload) == expected == saved
    return saved


def edits(seed):
    rng = Random(seed)
    for kind in ('stock', 'paint', 'schedule'):
        for size in (1, 3, 256):
            def event():
                lane = rng.choice((0, size - 1, rng.randrange(size)))
                if kind == 'stock':
                    arg = rng.randrange(-20, 21)
                elif kind == 'paint':
                    arg = rng.randrange(1 << 24), rng.choice((0, 1, 127, 254, 255))
                else:
                    arg = rng.randrange(100), rng.randrange(1, 11)
                return lane, arg

            source = tuple(event() for _ in range(40))
            tape = source
            changes = []
            for t in range(60):
                pos = rng.randrange(len(tape) + 1)
                remove = rng.randrange(min(6, len(tape) - pos) + 1)
                add = tuple(event() for _ in range(rng.randrange(6)))
                if t % 20 == 0:
                    pos, remove, add = 0, len(tape), ()
                elif t % 20 == 1:
                    pos, remove, add = 0, 0, source[::-1]
                elif t % 5 == 0:
                    add = (event(),) * 3
                changes.append((pos, remove, add))
                tape = tape[:pos] + add + tape[pos + remove:]
            check((kind, (10,) * size, source, tuple(changes)))


def main():
    labels = trial.label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    saved = []
    for seed in (1, 2):
        jobs = trial.cases(seed)
        assert tuple(jobs) == ('first', 'second', 'third', 'adverse')
        assert jobs == trial.cases(seed)
        for payload in jobs.values():
            shape(payload)
            answer = check(payload)
            shape(answer)
            assert max(len(repr(payload)), len(repr(answer))) < 1 << 20
            saved.append((payload, answer))
        edits(seed)
    assert all(a != b for a, b in zip(trial.cases(1).values(), trial.cases(2).values()))
    for payload, answer in reversed(saved):
        assert trial.direct(payload) == answer

    example = ('stock', (5, 3), ((0, -4), (1, 2), (0, -3)), ((0, 1, ()),))
    assert check(example) == (((1, 5, 1), (1, 5)), ((5, 2), (2, 5)))
    check(('schedule', (0, 0), (), ()))
    check(('paint', (0,), (), ((0, 0, ()), (0, 0, ((0, (0, 0)),)))))
    print('All differential and payload checks passed.')


if __name__ == '__main__':
    main()
