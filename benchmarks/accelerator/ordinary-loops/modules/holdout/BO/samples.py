"""Calendar ranges and returned totals can continue at column zero."""


def cases():
    notes = b"# The calendar counts whole days from the start of the year.\n" * 90
    weekly = notes + br"""STEP = 7

def weekly(start, stop):
    count = 0
    for day in range(start, \
stop, 7):
        count += 1
    return count

def daily(n):
    return n
"""
    fees = br"""def fees(n):
    subtotal = 0
    for day in range(n):
        subtotal += day
    return subtotal \
+ 2 * n \
+ 1

BASE = 1
""" + notes
    shared = b"""# Common visits
def shared(n):
    first = range(0, n, 7)
    second = range(
        2,
        n,  # exclusive stop
        5
)
    return sum(
        day in second
        for day in first
    )

LABEL = 'visits'
"""
    visits = (
        b"BASE = 0\r\n"
        b"def visits(n):\r\n"
        b"    return \\\r\n"
        b"sum(1 for day in range(0, n, 7))\r\n"
        b"\r\nLAST = 6\r\n"
    )
    credits = br"""# Credits accrue on alternate days.
def credits(n):
    return sum(day for day in \
        range(1, n, 2)) + \
        n
"""
    revised = notes + br"""def count(n):
    return sum(1 for day in range(1, n, 7))

def count(n):
    return sum(1 for day in range(1, n, \
14))
"""
    offset = br"""# The base payment is charged once.
def charge(n):
    return 8 * n \
+ 4
"""
    other = br"""def workdays(n):
    return sum(1 for i in range(n) if i % 7 < 5)

def weekends(n):
    return n - \
        workdays(n)
"""
    nested = br"""# Days before the next review
def planning(n):
    def days(n):
        return 7 * \
            n
    return days(n) + 1
"""
    example = br'''"""An example of fortnightly billing.

def bills(n):
    return sum(1 for i in range(0, n, \
14))
"""

PERIOD = 14
'''
    return (
        (weekly, 93, "weekly"),
        (fees, 1, "fees"),
        (shared, 2, "shared"),
        (visits, 2, "visits"),
        (credits, 2, "credits"),
        (revised, 94, "count"),
        (offset, 4, "charge"),
        (other, 1, "weekends"),
        (nested, 3, "days"),
        (example, 3, "bills"),
    )
