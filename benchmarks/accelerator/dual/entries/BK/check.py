"""Standalone checks for a first-call map with two ordered stages."""

import sys

import candidate


def reject(*args):
    raise AssertionError('unexpected operation on a nonprimitive')


class HostileMeta(type):
    __hash__ = __eq__ = __ne__ = __repr__ = reject


class Opaque(metaclass=HostileMeta):
    __slots__ = ()
    __hash__ = __eq__ = __ne__ = __repr__ = __str__ = __bool__ = reject


class HiddenInt(int):
    __hash__ = __eq__ = __ne__ = __repr__ = __str__ = __int__ = reject


class HiddenBytes(bytes):
    __hash__ = __eq__ = __ne__ = __repr__ = __bytes__ = reject


class HiddenText(str):
    __hash__ = __eq__ = __ne__ = __repr__ = __str__ = reject


class Unhashable:
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = __repr__ = __bool__ = reject


def exact(got, expected):
    assert type(got) is tuple and len(got) == len(expected)
    for value, wanted in zip(got, expected):
        assert type(value) is type(wanted)
        assert value == wanted


def identity(value):
    return value


def example():
    def group(ticket):
        return ticket.partition(b'/')[0]

    def heading(code):
        return b'Gate ' + code.upper()

    tickets = (b'a/041', b'b/010', b'a/038', b'c/100')
    exact(candidate.run(group, heading, tickets),
          (b'Gate A', b'Gate B', b'Gate A', b'Gate C'))
    exact(candidate.run(group, heading, ()), ())
    exact(candidate.run(group, heading, tickets[:1]), (b'Gate A',))
    exact(candidate.run(group, heading, tickets * 10),
          (b'Gate A', b'Gate B', b'Gate A', b'Gate C') * 10)


def distributions():
    def check(items, prepare, shared):
        events = []

        def finish(x):
            events.append(x)
            return x * 3 - 2

        answer = candidate.run(prepare, finish, items)
        exact(answer, tuple(prepare(x) * 3 - 2 for x in items))
        if shared:
            assert len(events) < len(items)
        else:
            assert events == list(items)
        return answer

    distinct = tuple(range(10000))
    check(distinct, identity, False)
    check((3, 5, 3, 1) * 2500, identity, True)
    check(distinct, lambda x: x % 5, True)
    check(distinct, lambda x: x if x < 5000 else x % 3, True)
    check(distinct, lambda x: x % 3 if x < 5000 else x, True)
    # A full table must still hit on its current keys and admit a new one.
    paired = tuple(x // 2 for x in distinct)
    check(paired, identity, True)
    modulus = sys.hash_info.modulus
    collisions = (-1, -2, 0, modulus, -modulus, 2 * modulus, 1 << 180) * 90
    check(collisions, identity, True)
    # The next job gets a different finish and must not reuse the first one.
    saved = check(distinct, lambda x: x % 4, True)
    exact(candidate.run(lambda x: x % 4, str, distinct), tuple(str(x % 4) for x in distinct))
    assert saved[0] == -2


def mixed():
    items = (b'x', 'x', 1, True, 1.0, HiddenInt(1), HiddenBytes(b'x'),
             HiddenText('x'), Opaque(), Unhashable(), None) * 100
    expected = (None, False, 0, 1, 2, 'I', 'B', 'T', 'O', 'U', 'N') * 100
    calls = []

    def finish(value):
        kind = type(value)
        calls.append(kind)
        if kind is bytes:
            return None
        if kind is str:
            return False
        if kind is int:
            return 0
        if kind is bool:
            return 1
        if kind is float:
            return 2
        if kind is HiddenInt:
            return 'I'
        if kind is HiddenBytes:
            return 'B'
        if kind is HiddenText:
            return 'T'
        if kind is Opaque:
            return 'O'
        if kind is Unhashable:
            return 'U'
        assert kind is type(None)
        return 'N'

    exact(candidate.run(identity, finish, items), expected)
    for kind in (bool, float, HiddenInt, HiddenBytes, HiddenText, Opaque, Unhashable):
        assert sum(t is kind for t in calls) == 100
    # A cached result can itself reject truth tests, equality and hashing.
    result = candidate.run(lambda x: x % 2, lambda x: Opaque(), tuple(range(100)))
    assert type(result) is tuple and len(result) == 100
    assert all(type(value) is Opaque for value in result)

    # Fill the shared capacity across three types, then revisit old keys.
    many = tuple(key for i in range(1800)
                 for key in (i, str(i), str(i).encode('ascii')) for _ in range(2))
    exact(candidate.run(identity, identity, many + many[:120]), many + many[:120])


def failure_after_hits():
    events = []

    def prepare(x):
        events.append(('prepare', x))
        return x // 4

    def finish(x):
        events.append(('finish', x))
        if x == 1:
            raise KeyError('unknown group')
        return False

    try:
        candidate.run(prepare, finish, tuple(range(40)))
    except KeyError as error:
        assert error.args == ('unknown group',)
    else:
        raise AssertionError('forgot callback failure after reuse')
    assert events == [('prepare', 0), ('finish', 0), ('prepare', 1),
                      ('prepare', 2), ('prepare', 3), ('prepare', 4), ('finish', 1)]


def errors():
    for length, bad in ((1, 0), (4, 2), (90, 0), (90, 11), (90, 28), (90, 52),
                        (90, 89), (500, 200), (500, 499)):
        for stage in ('prepare', 'finish'):
            for error in (KeyError, StopIteration, ValueError):
                trace = []

                def prepare(x):
                    trace.append(('prepare', x))
                    if x == bad and stage == 'prepare':
                        raise error('stop')
                    return x

                def finish(x):
                    trace.append(('finish', x))
                    if x == bad and stage == 'finish':
                        raise error('stop')
                    return x

                try:
                    candidate.run(prepare, finish, tuple(range(length)))
                except Exception as caught:
                    wanted = RuntimeError if error is StopIteration else error
                    assert type(caught) is wanted
                    if error is not StopIteration:
                        assert caught.args == ('stop',)
                else:
                    raise AssertionError('lost callback error')
                expected = [(name, x) for x in range(bad) for name in ('prepare', 'finish')]
                expected.append(('prepare', bad))
                if stage == 'finish':
                    expected.append(('finish', bad))
                assert trace == expected


if __name__ == '__main__':
    example()
    distributions()
    mixed()
    failure_after_hits()
    errors()
    print('All value, type, ordering and error checks passed.')
