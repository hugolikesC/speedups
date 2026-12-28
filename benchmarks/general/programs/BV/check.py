"""Full differentials, scalar semantics and composition counts."""

import trial


def _allowed(value, depth=0):
    assert depth <= 12
    if type(value) is tuple:
        for item in value:
            _allowed(item, depth + 1)
    elif type(value) is int:
        assert value.bit_length() <= 256
    elif type(value) is str:
        assert value.isascii()
    else:
        assert type(value) in (bytes, bool, type(None))


def _path(kind, context, state, program):
    for action in program:
        if kind == "route":
            r, c = divmod(state, 16)
            dr, dc = ((-1, 0), (1, 0), (0, -1), (0, 1))[action]
            target = 16 * ((r + dr) % 16) + (c + dc) % 16
            if context[state] == context[target] == 0:
                state = target
        elif kind == "stock":
            new = state + context[action]
            if new >= 0:
                state = min(255, new)
        else:
            a, b = context[1][action]
            if state == a:
                state = b
            elif state == b:
                state = a
    return state


def _verify(payload, full):
    kind, context, program, edits = payload
    before = repr(payload)
    result = trial.optimized(payload)
    assert result == trial.strong(payload) == trial.direct(payload)
    assert repr(payload) == before
    assert type(result) is tuple and len(result) == 1 + len(edits)
    for value in (payload, result):
        _allowed(value)
        assert len(repr(value)) < 2**20

    program = list(program)
    starts = context[0] if kind == "sprite" else bytes(range(256))
    for i, snapshot in enumerate(result):
        if i:
            index, action = edits[i - 1]
            program[index] = action
        assert type(snapshot) is bytes and len(snapshot) == len(starts)
        if full:
            assert snapshot == bytes(_path(kind, context, s, program) for s in starts)
        elif i in (0, len(edits) // 2, len(edits)):
            for offset in (0, 1, 15, 16, 127, len(starts) - 1):
                assert snapshot[offset] == _path(kind, context, starts[offset], program)
    return result


def _count(function, payload, expected):
    count = 0

    def compose(a, b):
        nonlocal count
        count += 1
        return a.translate(b)

    assert function(payload, compose) == expected
    return count


def main():
    labels = trial.label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    samples = [trial.cases(seed) for seed in (1, 2)]
    assert all(samples[0][k] != samples[1][k] for k in samples[0])
    saved = []
    print("seed case full block tree")
    for seed, jobs in enumerate(samples, 1):
        assert list(jobs) == ["first", "second", "third", "adverse"]
        assert jobs == trial.cases(seed)
        for name, payload in jobs.items():
            result = _verify(payload, False)
            saved.append((result, repr(result)))
            print(seed, name, *(_count(f, payload, result) for f in
                               (trial._whole, trial._blocks, trial._tree)))

    board = bytes(int(i in (0, 15, 17, 128, 255)) for i in range(256))
    pairs = (b"ab", b"bc", b"ac", b"aa")
    for kind, context in (("route", board), ("stock", (-255, 255, -7, 0)),
                          ("sprite", (b"abcba", pairs))):
        for size in (1, 2, 7, 8, 9, 15, 16, 17, 31, 33):
            program = bytes((i * i + 3 * i + 1) % 4 for i in range(size))
            edits = ((0, 1), (size - 1, 0), (size // 2, 3),
                     (size // 2, 3), (0, 2), (size - 1, 1))
            _verify((kind, context, program, edits), True)

    # Changing an early step can be hidden by a later reset. Removing the
    # reset must reveal the edited prefix, including after early termination.
    masked = ("stock", (0, 1, 255), bytes([0, 2]) + bytes(15), ((0, 1), (1, 0)))
    first, second, third = _verify(masked, True)
    assert first == second == b"\xff" * 256 and third[0] == 1
    assert all(repr(answer) == old for answer, old in saved)
    print("OK: eight generated jobs, 31 full scalar fixtures and saved snapshots")


if __name__ == "__main__":
    main()
