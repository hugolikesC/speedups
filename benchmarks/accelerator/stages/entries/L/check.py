"""Check print jobs against scalar conversion and hand-worked labels."""

import re

import application


def _batch(tickets, expected=None):
    direct = tuple(map(application.finish, map(application.prepare, tickets)))
    actual = application.fast(tickets)
    assert type(actual) is tuple and actual == direct
    for results in (direct, actual):
        assert all(type(s) is str and s.isascii() and s.isprintable()
                   and 1 <= len(s) <= 120 for s in results)
    if expected is not None:
        assert direct == expected


def _hand():
    tickets = (
        b"0000/1000000001/0001",
        b"1234/1000000001/0002",
        b"1200/1000000001/0003",
        b"0034/1000000002/0001",
        b"9999/1000000002/0002",
    )
    expected = (
        "White smooth card, 74 x 105 mm, 1 sheet",
        "Ivory linen card, 210 x 297 mm, 20 sheets",
        "Ivory linen card, 74 x 105 mm, 1 sheet",
        "White smooth card, 210 x 297 mm, 20 sheets",
        "Black flecked card, 300 x 300 mm, 250 sheets",
    )
    assert tuple(map(application.prepare, tickets)) == (0, 1234, 1200, 34, 9999)
    _batch(tickets, expected)
    _batch(tickets[::-1], expected[::-1])
    _batch((tickets[0],) * 97, (expected[0],) * 97)
    _batch((tickets[-1], tickets[0]) * 40, (expected[-1], expected[0]) * 40)
    _batch((), ())


def _jobs(seed):
    pool = application.make(seed, 8192, 8192)
    residues = tuple(map(application.prepare, pool))
    assert len(set(residues)) == 8192
    for n, k in ((0, 0), (1, 1), (32, 1), (129, 17), (201, 100),
                 (306, 5), (8192, 127), (8192, 8191), (8192, 8192)):
        tickets = application.make(seed, n, k)
        assert type(tickets) is tuple and len(tickets) == len(set(tickets)) == n
        assert tickets == application.make(seed, n, k)
        assert all(type(x) is bytes and re.fullmatch(rb"[0-9]{4}/[0-9]{10}/[0-9]{4}", x)
                   for x in tickets)
        codes = tuple(map(application.prepare, tickets))
        assert len(set(codes)) == k
        for i, value in enumerate(codes):
            assert type(value) is int and 0 <= value <= 9999
            assert value == residues[i % k] == int(tickets[i][:4])
        _batch(tickets)
        _batch(tickets[1::2] + tickets[::2])
    return pool


def main():
    title = application.label()
    assert type(title) is str and re.fullmatch(r"[a-zA-Z0-9 -]{1,60}", title)
    _hand()
    one, two = _jobs(1), _jobs(2)
    assert set(one).isdisjoint(two)
    mixed = tuple(x for pair in zip(one[::2], two[::-2]) for x in pair)
    _batch(mixed)
    _batch(mixed[17:37] + mixed[:10] + mixed[17:37])

    # Cover every stock and pack combination independently of the generator.
    for start in (0, 5000):
        catalogue = tuple(b"%04d/1000000001/%04d" % (start + i, i + 1)
                          for i in range(5000))
        _batch(catalogue[::-1])
    print("Passed ticket, catalogue, residue, ordering and label checks.")


if __name__ == "__main__":
    main()
