"""Check the board keys, their physical order and the ticket generator."""

import application as app


def printable(value):
    assert type(value) is bytes and 1 <= len(value) <= 120
    assert all(32 <= c <= 126 for c in value)


def walking_order(item):
    # Independent numeric comparison in the direction of travel.
    _, location = item.split()
    aisle, bay, level, slot = location.upper().split(b'-')
    assert len(aisle) == len(level) == 2 and len(bay) == len(slot) == 1
    assert 1 <= int(aisle) <= 64 and 1 <= int(level) <= 8
    assert b'A' <= bay <= b'Z' and b'A' <= slot <= b'Z'
    sign = 1 if int(aisle) % 2 else -1
    return int(aisle), sign * ord(bay), int(level), sign * ord(slot)


def compare(items):
    expected = tuple(map(app.finish, map(app.prepare, items)))
    result = app.fast(items)
    assert type(result) is tuple and result == expected
    for key in expected + result:
        printable(key)
        assert len(key) == 6
    return result


def manual():
    tickets = (b'P1-0001 01-a-01-z', b'P1-0002 02-Z-08-A',
               b'P1-0003 02-a-01-z', b'P1-0004 64-b-03-Y',
               b'P1-0005 12-M-04-N', b'P1-0006 02-z-08-a')
    assert app.prepare(tickets[3]) == b'64-B-03-Y'
    assert compare(tickets) == (b'01A01Z', b'02A08Z', b'02Z01A',
                                b'64Y03B', b'12N04M', b'02A08Z')
    assert compare(()) == ()
    assert compare(tickets[:1] * 3) == (b'01A01Z',) * 3


def letter_pairs():
    # Walk all bay and bin pairs in physical order on either side of 10.
    alphabet = b'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    for aisle, sequence in ((b'09', alphabet), (b'10', alphabet[::-1])):
        items = tuple(b'P2-%04d %s-%c-07-%c' % (26 * i + j + 1, aisle, bay, slot)
                      for i, bay in enumerate(sequence.lower())
                      for j, slot in enumerate(sequence))
        expected = tuple(b'%s%c07%c' % (aisle, bay, slot)
                         for bay in alphabet for slot in alphabet)
        assert compare(items) == expected


def generated(seed):
    pool = tuple(map(app.prepare, app.make(seed, 8192, 8192)))
    assert len(set(pool)) == 8192
    for n, k in ((0, 0), (1, 1), (32, 1), (129, 17), (513, 128),
                 (8192, 127), (8192, 8191), (8192, 8192)):
        items = app.make(seed, n, k)
        assert type(items) is tuple and len(items) == len(set(items)) == n
        assert items == app.make(seed, n, k)
        assert len({item.split()[0] for item in items}) == n
        prepared = tuple(map(app.prepare, items))
        assert len(set(prepared)) == k
        for i, (item, place) in enumerate(zip(items, prepared)):
            printable(item)
            printable(place)
            assert place == item.split()[1].upper() == pool[i % k]
        keys = compare(items)
        assert len(set(keys)) == k
        by_key = sorted(range(n), key=keys.__getitem__)
        by_route = sorted(range(n), key=lambda i: walking_order(items[i]))
        assert by_key == by_route
        permutation = items[1::2][::-1] + items[::2]
        assert compare(permutation) == keys[1::2][::-1] + keys[::2]
    return items


def main():
    name = app.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and '|' not in name
    manual()
    letter_pairs()
    a = generated(1)
    b = generated(2)
    assert a != b and app.prepare(a[0]) != app.prepare(b[0])
    mixed = a[::7] + b[::-11] + a[23:42] * 3
    saved = compare(mixed)
    assert compare(mixed[::-1]) == saved[::-1]
    assert compare(mixed) == saved
    print('Ticket identity, location reuse, exact keys and walking order passed.')


if __name__ == '__main__':
    main()
