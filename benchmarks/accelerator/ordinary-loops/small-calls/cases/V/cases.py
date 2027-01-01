"""Check loop lengths after Python binds omitted and explicit arguments.

A default can hide a long run, and a large price can multiply a tiny one.
Two small axes can cross the threshold together. In tickets, a keyword
called n goes into metadata and leaves the positional count unchanged.
"""


def stamps(n=1024, /, *, price=3):
    return sum(i * price + 1 for i in range(n))


def copies(rate, *, pages=2048):
    cost = 0
    for page in range(pages):
        cost += rate * (page + 1)
    return cost


def slots(start, /, *, stop):
    return sum(i * i for i in range(start, stop))


def labels(rows=16, /, *, columns=24):
    ink = 0
    for row in range(rows):
        for column in range(columns):
            ink += row + column + 1
    return ink


def tickets(n=720, /, **metadata):
    return sum(i + 1 for i in range(n))


def cases():
    return [
        (stamps, (), {}),
        (stamps, (2,), {"price": 900000}),
        (stamps, (383,), {}),
        (stamps, (384,), {}),
        (stamps, (385,), {}),
        (stamps, (), {"n": 2}),
        (copies, (2,), {}),
        (copies, (2,), {"pages": 1}),
        (copies, (), {"rate": 3, "pages": 4097}),
        (copies, (), {"pages": 1}),
        (slots, (-192,), {"stop": 193}),
        (slots, (9000,), {"stop": 9002}),
        (slots, (0,), {"stop": 8192}),
        (slots, (1,), {}),
        (slots, (1, 2), {}),
        (labels, (), {}),
        (labels, (11,), {"columns": 35}),
        (labels, (1,), {"columns": 0}),
        (tickets, (), {"n": 1}),
        (tickets, (2,), {"n": 720}),
    ]
