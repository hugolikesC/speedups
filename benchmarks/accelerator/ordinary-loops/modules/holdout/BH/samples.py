"""Examples printed in strings can share a name or even a body with live code."""


def cases():
    notes = b"# One tray holds a single row of parts.\n" * 140
    ledger = b"# Later columns contain the daily adjustments.\n" * 105
    bins = (
        b"def bins(n):\n    used = 0\n    for row in range(n):\n"
        b"        used += row + 1\n    return used\n"
    )
    return (
        (
            b'"""A rough estimate.\ndef total(n):\n    return n * n\n"""\n\n'
            b'def total(n):\n    result = 0\n    for i in range(n):\n'
            b'        result += 2*i + 1\n    return result\nunit = 1\n',
            6, "total",
        ),
        (
            b'example = """Sample inventory.\n' + bins +
            b'\ndef unused(n):\n    return n - bins(n)\n"""\n\n' + bins,
            2, "bins",
        ),
        (
            b"guide = r'''Previous tray layout.\ndef trays(n):\n"
            b"    return 2 * n\n'''\n" + notes +
            b"def trays(n):\n    count = 0\n    for row in range(n):\n"
            b"        count += row + 2\n    return count\n\ncapacity = 16\n",
            5 + 140, "trays",
        ),
        (
            b'def instructions():\n    """Price sheet illustration.\n'
            b'def charge(n):\n    return 7 * n\n\nEnd of example.\n'
            b'    """\n    return 7\n\ndef charge(n):\n    s = 0\n'
            b'    for i in range(n):\n        s += 7 + i\n    return s\n',
            3, "charge",
        ),
        (
            b'# Ledger guide\nreference = """Draft.\ndef balance(n):\n'
            b'    return n\n"""\n\ndef balance(n):\n    result = 0\n'
            b'    for day in range(n):\n        result -= day\n'
            b'    return result\n\nscale = 100\n' + ledger,
            7, "balance",
        ),
        (
            notes + b"sample = '''One display option.\ndef trays(n):\n"
            b"    return n\n\n# Total quoted above.\n'''\n"
            b"def trays(n):\n    result = 1\n    for i in range(n):\n"
            b"        result += 3*i\n    return result\n",
            140 + 2, "trays",
        ),
        (
            b'example = ("""Sample bin allocation.\n' + bins +
            b'""")\n\n# Actual allocation\n' + bins.rstrip(),
            10, "bins",
        ),
        (
            b"'''Old daily tally.\r\ndef daily(n):\r\n    return n\r\n'''\r\n"
            b"def daily(n):\r\n    s = 0\r\n    for day in range(n):\r\n"
            b"        s += day * day\r\n    return s\r\n" + ledger,
            5, "daily",
        ),
    )
