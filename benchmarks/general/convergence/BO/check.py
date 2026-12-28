"""Validate the layout table independently and replay every event in order."""

from workload import cases, special


def layout_step(event, state):
    # Decode into a page side, an on-page column and a count of occupied lines.
    side, offset = divmod(state, 122)
    col, used = divmod(offset, 61)
    if event == 122:
        return 122
    if event == 121:
        return (1 - side) * 122
    remainder = 0
    if event != 120:
        lines = event + 1 if event < 60 else event - 59
        if used + lines <= 60:
            return state + lines
        remainder = lines
        if event < 60:
            # Enumerate legal breaks and keep the longest fitting first part.
            for first in range(2, lines - 1):
                if used + first <= 60:
                    remainder = lines - first
    if col == 1:
        side = 1 - side
    return side * 122 + (1 - col) * 61 + remainder


def reference(table, histories):
    results = []
    for s, stream in histories:
        for e in stream:
            s = table[e][s]
        results.append(s)
    return tuple(results)


def verify(name, table, batch):
    expected = reference(table, batch)
    actual = special(name, table, batch)
    if type(actual) is not tuple or any(type(x) is not int for x in actual) or actual != expected:
        raise AssertionError('incorrect answer type, value or order')
    return actual, expected


def validate(name, table, batch):
    if (type(name) is not str or not 1 <= len(name) <= 80 or not name.isascii()
            or not all(c.isalpha() or c in ' -' for c in name)):
        raise AssertionError('label')
    if (type(table) is not tuple or len(table) != 123 or
            any(type(row) is not bytes or len(row) != 244 or max(row) >= 244 for row in table)):
        raise AssertionError('table')
    if type(batch) is not tuple or not 8 <= len(batch) <= 128:
        raise AssertionError('batch')
    total = 0
    starts = set()
    for entry in batch:
        if type(entry) is not tuple or len(entry) != 2:
            raise AssertionError('entry')
        s, stream = entry
        if (type(s) is not int or not 0 <= s < 244 or type(stream) is not bytes
                or len(stream) > 65536 or max(stream, default=0) >= 123):
            raise AssertionError('history')
        total += len(stream)
        starts.add(s)
    if not 32768 <= total <= 262144 or not {0, 1, 242, 243} <= starts or len(starts) != len(batch):
        raise AssertionError('budget or initial states')
    return total


def main():
    saved = []
    previous = None
    for seed in (1, 2):
        generated = cases(seed)
        if type(generated) is not dict or len(generated) != 1 or generated != cases(seed):
            raise AssertionError('case construction')
        name, pair = next(iter(generated.items()))
        if type(pair) is not tuple:
            raise AssertionError('payload')
        table, batch = pair
        size = validate(name, table, batch)
        if previous and (previous[:2] != (name, table) or previous[2] == batch):
            raise AssertionError('seed variation')
        previous = name, table, batch
        saved.append(verify(name, table, batch))
        lengths = [len(events) for _, events in batch]
        print(seed, len(batch), 'histories,', size, 'events, lengths', min(lengths), max(lengths))

    verify(name, table, ())
    verify(name, table, tuple((s, b'') for s in range(244)))
    for e, row in enumerate(table):
        for s, dest in enumerate(row):
            if dest != layout_step(e, s):
                raise AssertionError(('layout', e, s, dest))
            if e != 122 and row[(s + 122) % 244] != (dest + 122) % 244:
                raise AssertionError('page symmetry')
        verify(name, table, tuple((s, bytes((e,))) for s in range(244)))

    if [e for e, row in enumerate(table) if len(set(row)) == 1] != [122]:
        raise AssertionError('unexpected constant transition')
    test = ((57, bytes((3, 119))), (243, bytes((121,))), (0, bytes((120,)) * 4),
            (1, bytes((122, 122, 1))), (0, bytes((122, 119, 121, 122))))
    if verify(name, table, test)[0] != (182, 0, 0, 124, 122):
        raise AssertionError('boundary example')
    verify(name, table, tuple((s, bytes(range(122)) * 2) for s in range(244)))
    if any(old != expected for old, expected in saved):
        raise AssertionError('saved answers changed')
    print('All 30012 single transitions and edge checks passed')


if __name__ == '__main__':
    main()
