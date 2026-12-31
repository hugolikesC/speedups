"""Number the outer sheets of consecutive folded booklet sections."""

from random import Random


NAMES = ("sheet_no", "sheets", "front_left", "front_right", "back_left", "back_right")
SOURCE = (
    "sheet_no += sheets\n"
    "front_left, front_right = front_left + 4 * sheets, front_left + 1\n"
    "back_left, back_right = front_right + 1, front_left - 1"
)


def generate(seed):
    """Start at the outer sheet of a section in a page-numbered print run."""
    rng = Random(seed)
    sheets = rng.choice((1, 2, 3, 4, 6, 8))
    completed = rng.randrange(32)
    sheet_no = 1 + completed * sheets
    first = 1 + completed * 4 * sheets
    last = first + 4 * sheets - 1
    return sheet_no, sheets, last, first, first + 1, last - 1


def direct(state, ticks):
    """Advance by whole sections and give the outer sheet's two faces."""
    sheet_no, sheets, front_left, front_right, back_left, back_right = state
    for _ in range(ticks):
        sheet_no += sheets
        front_left, front_right = front_left + 4 * sheets, front_left + 1
        back_left, back_right = front_right + 1, front_left - 1
    return sheet_no, sheets, front_left, front_right, back_left, back_right
