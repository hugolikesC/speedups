"""Count display arrangements for a synthetic booklet press demonstration.

A trial run prints x photo booklets and y text booklets, all individually
numbered. The grid specifies the candidate quantities of each style. Each
run must fit its ink budget in tenths of a millilitre, its supply of paper
sheets and its binding time in seconds. Each budget is a percentage of
what the largest candidate mix would require, rounded down to whole units.

The first two stands each show a closed copy, one photo and one text.
A third stand shows any remaining copy opened at one inside spread.
A booklet of s folded sheets has 4s pages, including the front and back
covers, so it offers 2s-1 inside spreads. With P and T spreads per style,
the first two choices leave (x-1)P + (y-1)T openings for the third.
The score sums x*y times that number across feasible runs. A run with
too few copies to fill the stands contributes zero.
"""

from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    # Photo samples take more ink, text samples take more sheets, and
    # both need similar time on the binding station.
    photo_ink, text_ink = rng.randint(14, 19), rng.randint(3, 6)
    photo_sheets, text_sheets = rng.randint(3, 5), rng.randint(9, 11)
    photo_time, text_time = rng.randint(11, 13), rng.randint(10, 12)

    x = max(0, width-1)
    y = max(0, height-1)
    ink = (photo_ink*x + text_ink*y)*rng.randint(48, 53)//100
    sheets = (photo_sheets*x + text_sheets*y)*rng.randint(48, 52)//100
    seconds = (photo_time*x + text_time*y)*rng.randint(44, 47)//100
    rules = ((photo_ink, text_ink, ink),
             (photo_sheets, text_sheets, sheets),
             (photo_time, text_time, seconds))

    photo = 2*photo_sheets-1
    text = 2*text_sheets-1
    c = (0, 0, 0, 0, -photo-text, 0, 0, photo, text, 0)
    return width, height, rules, c


def direct(width, height, rules, c):
    """Check the three resources in order of increasing print quantities."""
    if width < 2 or height < 2:
        return 0
    (pi, ti, ink), (ps, ts, sheets), (pt, tt, seconds) = rules
    removed, photo, text = c[4], c[7], c[8]
    score = 0
    for x in range(width):
        if x == 0:
            continue
        # Positive unit costs turn each inclusive resource limit into
        # a maximum text quantity. All three maxima decrease or stay
        # fixed as x grows. Both styles must supply a closed copy.
        by_ink = (ink - pi*x)//ti
        by_paper = (sheets - ps*x)//ts
        by_time = (seconds - pt*x)//tt
        last_text = min(by_ink, by_paper, by_time)
        if last_text < 1:
            break
        # Each additional text booklet adds its spreads to the choices
        # for the open copy. Count the x closed photo choices once per row.
        openings = removed + photo*x
        subtotal = 0
        for y in range(height):
            if y > last_text:
                break
            subtotal += y*openings
            openings += text
        score += x*subtotal
    return score
