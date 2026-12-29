"""Functional and event-order checks for first-use two-stage mapping."""

from candidate import run


def exact(got, wanted):
    assert type(got) is tuple and len(got) == len(wanted)
    for value, reference in zip(got, wanted):
        assert type(value) is type(reference)
        assert value == reference


def identity(x):
    return x


def labels():
    events = []

    def shade(row):
        events.append(('read', row))
        return row.partition(b'|')[2].decode('ascii')

    def label(name):
        events.append(('label', name))
        return 'Paint shelf ' + name.title()

    rows = (b'A17|sand', b'B04|teal', b'C21|sand', b'B04|teal')
    exact(run(shade, label, ()), ())
    assert not events
    exact(run(shade, label, rows), ('Paint shelf Sand', 'Paint shelf Teal',
                                   'Paint shelf Sand', 'Paint shelf Teal'))
    assert events == [('read', rows[0]), ('label', 'sand'), ('read', rows[1]),
                      ('label', 'teal'), ('read', rows[2])]
    exact(run(shade, str.upper, rows[:1]), ('SAND',))
    exact(run(shade, str.upper, rows), ('SAND', 'TEAL', 'SAND', 'TEAL'))


def scale():
    items = tuple(range(10003))
    exact(run(lambda x: -x, lambda x: x - 7, items),
          tuple(-x - 7 for x in items))
    calls = []

    def project(x):
        calls.append(x)
        return (False, None, 0, b'', '')[x]

    wanted = (False, None, 0, b'', '')
    exact(run(lambda x: x % 5, project, items),
          tuple(wanted[x % 5] for x in items))
    assert len(calls) == 15  # Five intermediate values in each of three blocks.
    calls.clear()
    repeated = (b'a', b'b', b'c', b'd', b'e') * 2000
    exact(run(lambda x: x[0] - 97, project, repeated), wanted * 2000)
    assert len(calls) == 15
    assert hash(-1) == hash(-2)
    collisions = (-1, -2, -1, 0, -2, 1 << 180) * 12
    exact(run(identity, lambda x: x + 1, collisions),
          tuple(x + 1 for x in collisions))


def hostile():
    def forbidden(*args):
        raise AssertionError("unexpected operation on an opaque value")

    class Guard(type):
        __eq__ = __hash__ = forbidden

    class Opaque(metaclass=Guard):
        __slots__ = ()
        __bool__ = __eq__ = __hash__ = __repr__ = __str__ = forbidden

    class Number(int, metaclass=Guard):
        __eq__ = __hash__ = __int__ = forbidden

    class Text(str, metaclass=Guard):
        __eq__ = __hash__ = __str__ = forbidden

    class Blob(bytes, metaclass=Guard):
        __eq__ = __hash__ = __bytes__ = forbidden

    class Unhashable:
        __slots__ = ()
        __hash__ = None
        __eq__ = forbidden

    other = (Opaque(), Number(1), Text('a'), Blob(b'a'), Unhashable(),
             False, True, 1.0, None)
    # Late incompatible input after a repeated, apparently uniform prefix.
    items = (1,) * 64 + (other + ('a', b'a', 1, 0)) * 3
    starts, finishes = [], []

    def prepare(x):
        starts.append(x)
        return x

    def finish(x):
        finishes.append(x)
        return x

    saved = run(prepare, finish, items)
    assert type(saved) is tuple and len(saved) == len(starts) == len(items)
    assert len(finishes) == 3 * len(other) + 4
    for x, y in zip(saved, items):
        assert type(x) is type(y)
        if type(x) is int or type(x) is str or type(x) is bytes:
            assert x == y
        else:
            assert x is y
    # A cached final answer must not be compared or truth-tested either.
    token = Opaque()
    replies = run(identity, lambda x: token, (0, 1, 1, 0))
    assert len(replies) == 4 and all(x is token for x in replies)
    # Opaque inputs can produce ordinary, reusable intermediates.
    starts.clear()
    finishes.clear()
    exact(run(lambda x: 7 if type(prepare(x)) is Opaque else 9, finish,
              (token, token, Unhashable(), token)), (7, 7, 9, 7))
    assert len(starts) == 4 and finishes == [7, 9]


def boundary():
    events = []

    class Reader:
        def __getattribute__(self, name):
            raise AssertionError("callback inspection")

        def __call__(self, x):
            events.append(x)
            if x == -1:
                raise StopIteration
            return x

    # First block groups a duplicate, then reaches 4095 distinct keys.
    prefix = (0,) + tuple(range(4095))
    exact(run(Reader(), identity, prefix + (0,)), prefix + (0,))
    assert events == list(range(4095)) + [0]
    events.clear()
    try:
        run(Reader(), identity, prefix + (-1, 2))
    except RuntimeError:
        assert events == list(range(4095)) + [-1]
    else:
        raise AssertionError("partial output after a later block failed")


def failures():
    for rows in ((0, 1, 2, 3), (0, 0, 1, 2, 1, 3), (0, 1, 2), (2,)):
        for stage in ('prepare', 'finish'):
            for cls in (KeyError, StopIteration, ArithmeticError):
                error = cls('callback')
                events = []

                def prepare(x):
                    events.append(('prepare', x))
                    if stage == 'prepare' and x == 2:
                        raise error
                    return x // 2

                def finish(x):
                    events.append(('finish', x))
                    if stage == 'finish' and x == 1:
                        raise error
                    return x + 1

                try:
                    run(prepare, finish, rows)
                except Exception as caught:
                    if cls is StopIteration:
                        assert type(caught) is RuntimeError
                    else:
                        assert caught is error
                else:
                    raise AssertionError("missing callback exception")
                expected = [] if rows == (2,) else [
                    ('prepare', 0), ('finish', 0), ('prepare', 1)]
                expected.append(('prepare', 2))
                if stage == 'finish':
                    expected.append(('finish', 1))
                assert events == expected


if __name__ == '__main__':
    labels()
    scale()
    hostile()
    boundary()
    failures()
    print('Ordered map checks passed.')
