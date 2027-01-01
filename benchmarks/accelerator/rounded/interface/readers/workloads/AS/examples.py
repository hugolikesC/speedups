"""Paper planning for a sequence of folded course booklets.

Each class adds material and one reader. A duplex sheet folded once
holds four pages. The outer cover uses a separate sheet.
"""

from random import Random


def examples(seed):
    draw = Random(seed).randint
    n = draw(8, 20)
    pages = draw(6, 16)
    step = draw(1, 3)
    copies = draw(30, 90)
    base = dict(n=n, pages=pages, step=step)
    runs = dict(base, copies=copies)
    reverse = dict(n=n, step=step, last=pages + step * (n - 1), run=copies + n - 1)

    sheets = "((pages + step*x + 3)//4)"
    blanks = f"(4*{sheets} - (pages + step*x))"
    return (
        ("Text sheets for one proof per class",
         f"sum({sheets} for x in range(n))",
         base),
        ("Production sheets including covers",
         f"sum((copies+x)*(1+{sheets}) for x in range(n))",
         runs),
        # Charge paper per copy and one plate per face of each layout.
        ("Paper and plate costs in cents",
         f"sum((copies+x)*paper*{sheets} + 2*plate*((step*x + 3 + pages)//4) "
         "for x in range(n))",
         dict(runs, paper=draw(1, 5), plate=draw(20, 75))),
        # At depth j inside the cover, allow j times the sheet thickness
        # on each edge. Summing both edges gives thickness*y*(y+1).
        ("Proof trim allowances in micrometres",
         f"sum(thickness*{sheets}*(1 + ((2*(pages+step*x+3))//8)) for x in range(n))",
         dict(base, thickness=draw(50, 95))),
        ("Unused page slots from longest to shortest",
         "sum( (run - x) * (4 * ((last + 3 + (-step)*x) // 4) "
         "- (last - step*x)) for x in range(n) )",
         reverse),
        ("Total squared blank page penalties",
         f"sum((copies + x)*{blanks}**2 for x in range(n))",
         runs.copy()),
        # The answer insert needs its own rounded sheet count.
        ("Text and separate folded answer inserts",
         f"sum((copies+x)*({sheets} + ((answers + x + 3)//4)) for x in range(n))",
         dict(runs, answers=draw(1, 5))),
        # A cubic penalty multiplied by the growing run has degree four.
        ("Total cubic blank page penalties",
         f"sum((copies + x)*{blanks}**3 for x in range(n))",
         runs.copy()),
    )
