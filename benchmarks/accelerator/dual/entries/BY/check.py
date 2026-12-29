"""Deterministic checks of the two-stage batch contract."""

from sys import hash_info

from candidate import run


def identity(value):
    return value


def verify(prepare, finish, items):
    expected = tuple(finish(prepare(item)) for item in items)
    actual = run(prepare, finish, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for result, wanted in zip(actual, expected):
        assert type(result) is type(wanted) and result == wanted


def forbidden(*args):
    raise AssertionError('an opaque value was inspected')


class Meta(type):
    __eq__ = __ne__ = __hash__ = __bool__ = __repr__ = forbidden


class Opaque(metaclass=Meta):
    __slots__ = ()
    __getattribute__ = __eq__ = __ne__ = __str__ = __bool__ = __repr__ = forbidden
    __hash__ = None


class Number(int, metaclass=Meta):
    __eq__ = __ne__ = __hash__ = __int__ = __bool__ = forbidden


class Text(str, metaclass=Meta):
    __eq__ = __ne__ = __hash__ = __str__ = __bool__ = forbidden


class Blob(bytes, metaclass=Meta):
    __eq__ = __ne__ = __hash__ = __bytes__ = __bool__ = forbidden


class Callback:
    __getattribute__ = forbidden

    def __call__(self, value):
        return value


def classify(x):
    for position, kind in enumerate((int, str, bytes, float, bool, Number, Text, Blob, Opaque)):
        if type(x) is kind:
            return position
    return None


def check_values():
    # Each strip needs enough whole 25 mm units to cover its length.
    strips = ('door/51', 'edge/25', 'shelf/51', 'base/0', 'side/26')
    result = run(lambda s: int(s.split('/')[1]), lambda mm: (mm + 24) // 25, strips)
    assert result == (3, 1, 3, 0, 2)
    assert run(forbidden, forbidden, ()) == ()
    assert run(identity, identity, (None,)) == (None,)
    verify(identity, lambda x: (False, None, 0, '', b'')[x % 5], tuple(range(5)) * 400)
    verify(Callback(), Callback(), tuple(range(9500)))
    verify(Callback(), Callback(), ('same', b'same', 0, 1, True, False, -1, 1.0) * 300)
    p = hash_info.modulus
    colliding = (-1, -2, 1, 1 + p, 1 + 2 * p, -p - 1, 0, p, 2 * p, 1 << 511)
    verify(identity, lambda i: 7 * i, colliding * 500)
    verify(lambda i: colliding[i % len(colliding)], identity, tuple(range(9200)))


def check_opaque():
    private = (Opaque(), (Opaque(),), Number(1), Text('a'), Blob(b'a'), 1.0, True, None)
    mixed = (1, 'a', b'a') + private
    verify(identity, classify, mixed * 100)
    verify(lambda i: mixed[i % len(mixed)], classify, tuple(range(4000)))
    events = []

    def first(item):
        events.append('prepare')
        return item

    def last(item):
        events.append('finish')
        return item

    inputs = private * 80
    result = run(first, last, inputs)
    assert events == ['prepare', 'finish'] * len(inputs)
    assert len(result) == len(inputs) and all(a is b for a, b in zip(inputs, result))
    marker = Opaque()
    outputs = run(lambda i: i % 4, lambda value: marker, tuple(range(300)) * 3)
    assert len(outputs) == 900 and all(v is marker for v in outputs)


def check_changes():
    # A previously unseen intermediate starts recurring after a long distinct prefix.
    items = tuple(range(15000))
    first_calls = []
    last_calls = []

    def first(i):
        first_calls.append(i)
        return i if i < 14500 else -1

    def last(value):
        if value == -1:
            last_calls.append(value)
        return value + 1

    for _ in range(2):
        first_calls.clear()
        last_calls.clear()
        assert run(first, last, items) == tuple(range(1, 14501)) + (0,) * 500
        assert tuple(first_calls) == items
        assert 0 < len(last_calls) < 500

    # Repetition limited to the very end must still get a chance to register.
    for prefix in (8820, 8863, 9174):
        first_calls.clear()
        late = tuple(range(prefix)) + (16000,) * 13
        assert run(first, identity, late) == tuple(range(prefix)) + (-1,) * 13
        assert first_calls.count(16000) == 1

    # Change back to unique, then switch to repeated raw keys.
    mixed = tuple(i if i % 2 else str(i // 4) if i % 4 else str(i // 4).encode('ascii')
                  for i in range(9000))
    pairs = tuple(x for x in mixed for _ in range(2))
    verify(identity, identity, pairs + mixed[::-1] + (b'new', 'new', 35) * 1000)
    verify(lambda i: i // 32, lambda v: v * v, items + items[::-1])

    # Many distinct integers force eviction. A single string lives separately.
    def track_string(x):
        if type(x) is str:
            first_calls.append(x)
        return x

    first_calls.clear()
    replay = ('keep',) + tuple(i for i in range(4300) for _ in range(2)) + ('keep',)
    assert run(track_string, identity, replay) == replay
    assert first_calls == ['keep']
    first_calls.clear()
    assert run(lambda i: replay[i], track_string, tuple(range(len(replay)))) == replay
    assert first_calls == ['keep']

    for n in range(130):
        verify(lambda i: i & 1, identity, tuple(range(n)))
        verify(identity, identity, tuple(range(n)) + (n,) * (130 - n))


def check_errors():
    for size, point in ((1, 0), (113, 0), (113, 15), (113, 16), (113, 25),
                        (113, 46), (113, 47), (113, 81), (113, 112)):
        for stage in (0, 1):
            for error in (StopIteration, KeyError, ValueError, RuntimeError):
                failure = error('callback')
                events = []

                def prepare(i):
                    events.append((i, 0))
                    if i == point and stage == 0:
                        raise failure
                    return i

                def finish(i):
                    events.append((i, 1))
                    if i == point and stage == 1:
                        raise failure
                    return i

                try:
                    run(prepare, finish, tuple(range(size)))
                except Exception as caught:
                    if error is StopIteration:
                        assert type(caught) is RuntimeError
                    else:
                        assert caught is failure
                else:
                    raise AssertionError('missing error')
                assert events == [divmod(j, 2) for j in range(point * 2 + stage + 1)]

    # Real input and intermediate hits precede the callback exception.
    events = []
    failure = KeyError('new length')

    def length(row):
        events.append(row)
        return len(row)

    def convert(n):
        events.append(n)
        if n == 3:
            raise failure
        return None

    try:
        run(length, convert, ('a', 'a', 'b', 'cc', 'cc', 'ddd', 'later'))
    except KeyError as caught:
        assert caught is failure
    else:
        raise AssertionError('a callback KeyError was hidden')
    assert events == ['a', 1, 'b', 'cc', 2, 'ddd', 3]


if __name__ == '__main__':
    check_values()
    check_opaque()
    check_changes()
    check_errors()
    print('Two-stage checks passed.')
