"""Locate functions around adjacent string literals, example definitions
inside text and empty methods that share a name with a module function.
"""


def cases():
    notes = b"# One row of the printed packing schedule.\n" * 120
    offset = notes.count(b"\n")
    guide = notes + b'''caption = (
    "Packing guide. "
    """The old rule was:
def cartons(n):
    return n
"""
    "Use the new rule below."
)

def cartons(n):
    result = 0
    for i in range(n):
        result += i + 1
    return result

unit = "cartons"
'''

    panel = b"""class Display:
    def points(self):
        pass

    def reset(self):
        ('Optional '
         '''display hook.''')

def points(n):
    result = 0
    for i in range(n):
        result += i * i
    return result

footer = (
    'Total '
    '''points
per round'''
)
""" + b"# Row reserved for another display caption.\n" * 110

    short = b'''def subtotal(n):
    (
        "Add the charges. "
        """Earlier example:
def subtotal(n):
    return 2 * n
"""
        "Each charge now grows by one."
    )
    result = 0
    for i in range(n):
        result += i + 2
    return result

class Preview:
    def subtotal(self):
        ...
'''

    hooks = b"""class Report:
    def finish(self):
        pass

def finish():
    ('Optional closing step. '
     '''Leave the default
unchanged.''')

def amount(n):
    result = 0
    for i in range(n):
        result += 3 * i
    return result"""

    return (
        (guide, offset + 4, "cartons"),
        (guide, offset + 10, "cartons"),
        (panel, 2, "points"),
        (panel, 5, "reset"),
        (panel, 9, "points"),
        (short, 1, "subtotal"),
        (short, 5, "subtotal"),
        (short, 16, "subtotal"),
        (hooks, 5, "finish"),
        (hooks, 10, "amount"),
    )
