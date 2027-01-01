"""Count print-dialog test cases for a sequence of workbook chapters.

Each chapter has one more exercise than the previous one. It starts on
a fresh page with a fixed number of full reference pages. An introduction
and the exercises follow in a continuous run of text. The introduction
length, the lines per exercise and the page capacity are constant within
a workbook.

A print test chooses one exercise to highlight and sets the first and
last page independently. It tries all ordered pairs of chapter pages,
including reversed ranges to check the error message. That gives the
exercise count times the square of the assigned page count.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    # Subtracting the floor of a negative line count rounds up, even
    # when the final page is filled exactly.
    source = ("sum((initial + x) * (front - ((-intro - perexercise * (initial + x))"
              " // capacity))**2 for x in range(n))")
    params = {
        "n": n,
        "initial": rng.randint(2, 10),
        "front": rng.randint(1, 3),
        "intro": rng.randint(3, 15),
        "perexercise": rng.randint(5, 17),
        "capacity": rng.randint(38, 62),
    }
    return source, params


def direct(params):
    n = params["n"]
    initial = params["initial"]
    front = params["front"]
    intro = params["intro"]
    perexercise = params["perexercise"]
    capacity = params["capacity"]
    total = 0
    for x in range(n):
        exercises = initial + x
        pages = front - ((-intro - perexercise * exercises) // capacity)
        total += exercises * (pages * pages)
    return total
