"""Escaped quotation marks in notes before small integer totals."""


def cases():
    slips = br'''"The label \"pair\" means two slips per entry."

def slips(n):
    total = 0
    for i in range(n):
        total += 2 * (i + 1)
    return total

UNIT = "slips"
'''

    proof = br"""'''Count pages on the printer\'s proof.

The last heading reads \'Appendix\''''

# Each section starts with a title page.
def pages(n):
    total = 0
    for i in range(n):
        total += 1 + i
    return total
"""

    legend = br'''"""The old stamp sheet used one mark per card.

Here is the old \"single\" rule.
def marks(n):
    return n

The current sheet uses the label \"layered\""""
'''
    notes = b"# Each new card adds one more mark.\n" * 128
    sheet = legend + notes + b"""
def marks(n):
    total = 0
    for i in range(n):
        total += i + 1
    return total
"""
    actual = legend.count(b"\n") + notes.count(b"\n") + 2

    bundles = br"""def bundle_label():
    '''Use the shop\'s label \'full\' for a complete bundle.'''
    return "full"

def bundle(n):
    total = 0
    for i in range(n):
        total += 3 * i
    return total

""" + b"# A complete bundle has three parts.\n" * 130 + b'PARTS = 3\n'

    headings = b"# Tray inventory by shelf.\n" * 180
    trays = headings + br'''"""Three quotation marks (\""") separate the tray groups.
The first group is marked \"small\".
"""

def trays(n):
    total = 0
    for i in range(n):
        total += n - i
    return total'''

    tags = br"""'The tag\'s printed size is 2 inches.'
SIZE = 2

def tags(n):
    total = 0
    for i in range(n):
        total += (i + 1) * SIZE
    return total
"""

    draft = br"""'''A draft for the clerk\'s tally.

def pile(n):
    return 2 * n

The final sheet will be marked \'pairs\'.'''
FORMAT = "pairs"
"""

    return (
        (slips, 3, "slips"),
        (proof, 6, "pages"),
        (sheet, actual, "marks"),
        (bundles, 5, "bundle"),
        (trays, headings.count(b"\n") + 5, "trays"),
        (tags, 4, "tags"),
        (sheet, 4, "marks"),
        (draft, 3, "pile"),
        (bundles, 1, "bundle"),
        (proof, 5, "pages"),
    )
