"""Outdented paragraphs and example definitions can still belong to a docstring."""


def cases():
    heading = b'''UNIT = 1

def total(n):
    """Add the first n row offsets.

Examples
--------
With three rows the offsets are 0, 1 and 2.
"""
    s = 0
    for i in range(n):
        s += i
    return s

def double(n):
    return 2 * n
'''
    earlier = b"""def notes():
    '''An old flat rate looked like this.

def fees(n):
    return 3 * n
'''
    return 'current rates'

def fees(n):
    '''The first item costs one cent.
Every later item costs one cent more.
    '''
    return sum(i + 1 for i in range(n))
"""
    embedded = b'''def stacks(n):
    """Add the number of blocks in each layer.
The single layer helper is shown here.

def blocks(level):
    return level * level

The bottom layer has side length n.
    """
    s = 0
    for i in range(n):
        s += (i + 1) ** 2
    return s

LABEL = "blocks"
'''
    quotes = (
        b'# Example notation\n'
        b'def marks(n):\n'
        b'    """Count marks laid in pairs.\n'
        b"sample = '''two marks'''\n"
        b'# Marks start at zero.\n'
        b'"""\n'
        b'    return sum(2 * i for i in range(n))\n'
        b'\nBASE = 2\n'
    )
    nested = b"""def rows(n):
    '''Sum row numbers.
Each row has a unique index.
'''
    def index(i):
        return i + 1
    return sum(index(i) for i in range(n))

COUNT = 4
"""
    windows = (
        b'# Input sizes\r\n\r\n'
        b'def sizes(n):\r\n'
        b'    """Total occupied slots.\r\n'
        b'0 slots in the first group.\r\n'
        b'1 slot in the second group.\r\n'
        b'"""\r\n'
        b'    return sum(i for i in range(n))'
    )
    delimiters = (
        b'COUNT = 3\n'
        b'def characters(n):\n'
        b'    """Count the characters in n opening delimiters.\n'
        b'Each delimiter looks like \\""" in the text.\n'
        b'The closing delimiter is counted separately.\n'
        b'    """\n'
        b'    return sum(3 for i in range(n))\n'
        b'\nWIDTH = 3\n'
    )
    return (
        (heading, 3, "total"),
        (heading, 3, "double"),
        (earlier, 4, "fees"),
        (earlier, 9, "fees"),
        (embedded, 1, "stacks"),
        (embedded, 5, "blocks"),
        (quotes, 2, "marks"),
        (quotes, 4, "marks"),
        (nested, 1, "rows"),
        (nested, 5, "index"),
        (windows, 3, "sizes"),
        (delimiters, 2, "characters"),
    )
