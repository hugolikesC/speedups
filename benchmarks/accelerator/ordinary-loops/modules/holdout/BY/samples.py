"""Short integer totals surrounded by documentation with mixed quoting."""


def cases():
    cartons = b"# One more row of sealed cartons.\n" * 140 + b'''def cartons(n):
    """Count the 'sealed' cartons in rows marked "ready".

The old estimate for a single row was:
def cartons(n):
    return n

The new total includes every row.
    """
    total = 0
    for row in range(n):
        total += row + 1
    return total

spares = 4
'''
    bolts = b"""'''A bin's label reads "pairs".

An example using individual bolts instead:
def bolts(n):
    return n
'''

def bolts(n):
    '''Add each tray's "left" and 'right' rows.'''
    count = 0
    for i in range(n):
        count += 2 * i
    return count

""" + b"# Inspect the next tray.\n" * 200
    marks = b'''"""A group of three ticks looks like \'\'\' on a "full" card."""

def marks(n):
    """Total the "tick" marks on 'full' cards."""
    count = 0
    for i in range(n):
        count += 3 * (i + 1)
    return count

blank = 0
'''
    inches = b"""def inches(n):
    '''Read 1' as one foot and 1" as one inch.

Three inch marks side by side look like \"\"\".
    '''
    length = 0
    for i in range(n):
        length += 12 * i + 1
    return length

def feet(n):
    return n
"""
    headings = b"# Boxes marked 'open'.\n" b'# Boxes marked "sold".\n'
    labels = headings * 64 + rb'''# Labels on the end of a shelf
def labels(n):
    """Add 'plain' labels to the ones marked \"sale\".

    The mark "#" is part of a label.
    """
    amount = 0
    for i in range(n):
        amount += i + 2
    return amount
''' + b"# End of shelf.\n" * 160
    parts = b"""def parts(n):
    '''Count the "hinge" and 'pin' pieces.'''
    def pair(i):
        '''One pair's "pin" count.'''
        return 2 * i
    count = 0
    for i in range(n):
        count += pair(i)
    return count

# Spare pieces are counted separately.
"""
    return (
        (cartons, 141, "cartons"),
        (cartons, 145, "cartons"),
        (bolts, 4, "bolts"),
        (bolts, 8, "bolts"),
        (marks, 3, "marks"),
        (inches, 1, "inches"),
        (labels, 130, "labels"),
        (labels, 130, "label"),
        (parts, 3, "pair"),
        (parts, 1, "parts"),
    )
