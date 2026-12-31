"""Attendance ledger for overlapping three-session workshop cohorts."""

from random import Random


NAMES = ("intake", "alternate", "second", "third", "enrolled", "visits", "completed")
SOURCE = """enrolled += intake
visits += intake + second + third
completed += third
second, third = intake, second
intake, alternate = alternate, intake"""


def generate(seed):
    """Start with two current cohorts and a reconciled prior ledger."""
    rng = Random(seed)
    intake = rng.randint(12, 30)
    alternate = rng.randint(4, 16)
    second = rng.randint(0, 30)
    third = rng.randint(0, 30)
    completed = rng.randint(0, 6000)
    enrolled = completed + second + third
    visits = 3 * completed + second + 2 * third
    return intake, alternate, second, third, enrolled, visits, completed


def direct(state, ticks):
    intake, alternate, second, third, enrolled, visits, completed = state
    for _ in range(ticks):
        enrolled += intake
        visits += intake + second + third
        completed += third
        second, third = intake, second
        intake, alternate = alternate, intake
    return intake, alternate, second, third, enrolled, visits, completed
