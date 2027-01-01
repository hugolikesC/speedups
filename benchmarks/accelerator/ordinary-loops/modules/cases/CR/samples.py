"""Locate a small total after wrapped constants, escaped newlines and sample text.

A definition printed in a manual can occupy the same columns as the real
function. Its physical line must not be mistaken for a top-level statement.
"""


def cases():
    total = (
        b"def total(n):\n"
        b"    result = 0\n"
        b"    for i in range(n):\n"
        b"        result += 2 * i + 1\n"
        b"    return result\n"
    )
    tally = (
        b"def tally(n):\n"
        b"    count = 0\n"
        b"    for j in range(n):\n"
        b"        count += j * j\n"
        b"    return count\n"
    )
    prices = (
        b"RATES = (\n"
        b"    25, 45,\n"
        b"    60, 90,\n"
        b")\n"
        b"LIMIT = 1_200\n\n"
    )
    escaped = b'CAPTION = "Top\\nMiddle\\nBottom"\n'
    joined = (
        b'TITLE = "Sample heading \\\n'
        b'def total(n):\\\n'
        b' in the guide"\n'
    )
    adjacent = (
        b"HEADING = (\n"
        b"    'An example with three quotes \"\"\"'\n"
        b"    ' and a line break\\n'\n"
        b"    'before the next heading'\n"
        b")\n\n"
    )
    manual = (
        b'GUIDE = """Example subtotal\n'
        b'def total(n):\n'
        b'    return n + 1\n'
        b'\n'
        b'End of example.\n'
        b'"""\n\n'
    )
    notes = (
        b"# Printed notes\n"
        b"NOTES = '''First draft\n"
        b"def tally(n):\n"
        b"    return 2 * n\n"
        b"'''\n"
        b"VERSION = 2\n\n"
    )
    crlf = (notes + tally + b"END = 9\n").replace(b"\n", b"\r\n")
    return (
        (prices + total + b"MINIMUM = 2\n", 7, "total"),
        (escaped + total, 2, "total"),
        (joined + total, 4, "total"),
        (adjacent + tally, 7, "tally"),
        (manual + total + tally, 8, "total"),
        (crlf, 8, "tally"),
        (escaped + prices + tally, 8, "tally"),
        (escaped + total, 4, "total"),
        (joined + total, 2, "total"),
        (manual + total + tally, 2, "total"),
        (crlf, 3, "tally"),
        (adjacent + tally, 7, "tally_all"),
    )
