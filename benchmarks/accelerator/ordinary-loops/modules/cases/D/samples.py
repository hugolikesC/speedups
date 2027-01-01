"""Pair exact and stale line numbers after changing only an earlier docstring."""


def cases():
    target = (
        b"def total(n):\n"
        b"    amount = 0\n"
        b"    for i in range(n):\n"
        b"        amount += i + 1\n"
        b"    return amount\n"
    )
    module = target + b"\ndef total_rows(n):\n    return n\n"
    short = b'"""Count items in rows of increasing length."""\n'
    long = (
        b'"""Count items in rows of increasing length.\n'
        b"\n"
        b"The first row holds one item.\n"
        b"The last row holds n items.\n"
        b'"""\n'
    )
    # The example and the definition contain exactly the same bytes.
    example = b'"""Example implementation\n\n' + target + b'\n"""\n'

    helper = b"def row_size(i):\n"
    note = b"    '''Size of row i.\n\n    Rows start at zero.\n    '''\n"
    rest = b"    return i + 1\n\n" + module
    variants = (
        (module, 1, 2),
        (short + module, 2, 1),
        (long + module, 6, 2),
        (example + module, 10, 3),
        ((helper + rest).replace(b"\n", b"\r\n"), 4, 8),
        ((helper + note + rest).replace(b"\n", b"\r\n"), 8, 4),
    )
    return tuple(
        (source, line, "total")
        for source, exact, stale in variants
        for line in (exact, stale)
    )
