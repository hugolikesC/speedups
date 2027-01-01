"""Distinguish working functions from complete examples in Python help text."""


def cases():
    manual = b'''"""The first version counted only completed rows.

def total(n):
    count = 0
    for row in range(n):
        count += row
    return count
"""

def total(n):
    count = 0
    for row in range(n):
        count += row + 1
    return count
'''

    # The help panel repeats the real function verbatim.
    panel = b"""def points(n):
    return sum(3 * i for i in range(n))

help_text = '''Scoring example

def points(n):
    return sum(3 * i for i in range(n))

Each row is worth three times its index.
'''
"""

    # The real body continues after a flush-left example in its docstring.
    lesson = b'''def squares(n):
    """Add square areas. To count edges instead, use this example.

def edges(n):
    return sum(4 * side for side in range(n))
"""
    area = 0
    for side in range(n):
        area += side * side
    return area

unit = "tiles"
'''

    # Neither entry in this collection defines a callable in the module.
    cards = b"""examples = (
    '''Unit price
def charge(n):
    return n * 5
''',
    '''Bulk price
def charge(n):
    return n * 4
''',
)
"""

    notes = b'''title = "Seat counts"
example = r"""
def seats(n):
    return sum(range(n))
"""

# Include the front row.
def seats(n):
    return sum(i + 2 for i in range(n))
'''.replace(b"\n", b"\r\n")

    return (
        (manual, 3, "total"),
        (manual, 10, "total"),
        (panel, 1, "points"),
        (panel, 6, "points"),
        (lesson, 1, "squares"),
        (lesson, 4, "edges"),
        (cards, 3, "charge"),
        (cards, 7, "charge"),
        (notes, 3, "seats"),
        (notes, 8, "seats"),
        (notes, 8, "seat"),
    )
