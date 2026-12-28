# Offline paint matching for hobby projects

A hobby store searches its local recipe books for a batch of tinted paint. Each listing specifies a mixing base and an RGB swatch. Recipes using the same base share its jar stock and price. The model assumes pigments are available. A supplier listing can also appear among the favorites, so two positions can represent the same recipe.

Each seed supplies six books and an opening inventory. The ordinary stream switches between six saved projects over five rounds. A project restores its swatch, quantity, budget and ordered listings. Stock and price changes apply across projects. The adverse stream draws new target swatches and reordered selections from the same books. Both streams apply each frame's changes before choosing eight positions.

## Scoring and ties

A listing is the integer `(base << 24) | rgb`, with red in the high byte of the 24-bit color. Bases can have sparse IDs from 0 to 61. Each used base has fields such as `stock_4` and `price_4` for its available jars and unit price in cents. The other fields are the target `shade`, positive batch size `jars` and total `budget` in cents.

An insufficient or unaffordable base gives a raw score of −1 and a displayed grade of zero. Otherwise the raw error is `3*r*r + 6*g*g + b*b` for signed channel differences. The displayed grade is `256 - isqrt(error // 10)`, a simple weighted color heuristic ranging from 1 to 256. The search ranks higher grades first and breaks ties by earlier position. Blue differences of zero and three can tie even when all other channels agree. Sorting by unrounded error would change some results.

## Reusing an ordered selection

The specialist computes one eligibility bit per base for the current quote. A view is keyed by the target color and the complete ordered tuple of product codes. On first use it groups positions by base. Each group waits until it is eligible before the specialist computes its color grades. New positions enter the view's ordered list using `(256 - grade) * n + position` for a list of length n. The quotient gives the rounded loss and the remainder preserves position, including duplicates.

To answer, scan the ordered list through the eighth eligible position. Record the base bits examined, including those of rejected positions. A later request can reuse the answer if no unseen group becomes eligible and all the recorded bits agree. Every earlier rejection and acceptance then repeats, and later positions cannot displace a winner. If fewer than eight qualify, the scan reaches the end. Fill the remaining places with the earliest grade-zero positions. The first eight input positions necessarily contain enough of them.

A general evaluator could separate ranking dependencies from availability dependencies whenever a filter can only demote rows to a shared bottom grade. It could retain exactly the filter decisions used to establish a winning prefix. This shortcut requires stable relative order among eligible rows. A price adjustment that changes relative merit would need to invalidate that order.

## Checks and costs

Run `python3 -B check.py` with Python 3.10 or later. The checks compare every answer with fresh scoring and a complete sort. They include a hand-calculated example, all 16 availability patterns for four bases, reversed lists, different targets over one list and frames ranging from eight to 2,048 positions.

| Seed | Stream | Positions | Distinct views | Eligible positions | First eligible visits |
| --- | --- | ---: | ---: | ---: | ---: |
| 1 | Ordinary | 5,020 | 6 | 3,098 | 628 |
| 1 | Adverse | 4,670 | 30 | 2,871 | 2,871 |
| 2 | Ordinary | 4,970 | 6 | 3,072 | 678 |
| 2 | Adverse | 4,553 | 30 | 2,288 | 2,288 |

The direct calculation evaluates color error at every eligible position. The last column counts each position only on its first eligible visit within a view. These counts omit tuple hashing and equality, grouping, gate evaluation, ordering and filtering. The specialist retains one job's views, with storage proportional to their total distinct list lengths. A succession of new views pays those costs without reusing color work.
