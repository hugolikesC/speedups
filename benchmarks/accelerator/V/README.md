# Pantry top-ups for a recipe collection

A recipe browser shows how much to budget for one ingredient in each
alternative recipe. Each line is an independent quote against the stock
in that request. Comparisons leave the pantry unchanged.
The budget includes whole packs, and leftovers have no resale value.

The ordinary stream moves a portion slider from 2 through 19 servings
for 224 recipe lines in one pantry. The adverse stream pages through
bulk orders for 24 to 64 servings, each with its own stock and recipe
quantities. Both streams contain 18 frames of 224 requests. A frame has
no shared field updates. Results follow the input order including repeats.

## Price calculation

Each item is a 36-bit nonnegative integer. The low bits come first in
this table. The catalogue in `workload.py` lists small and large pack
weights and prices for eight staples, in grams and cents.

| Bits | Field |
| --- | --- |
| 0–2 | Ingredient code from 0 through 7 |
| 3–14 | Stock from 0 through 4095 grams |
| 15–18 | Printed serving count minus one |
| 19–24 | Requested serving count minus one |
| 25–35 | Printed ingredient weight from 1 through 2047 grams |

Scale the printed weight by requested servings divided by printed servings,
then subtract stock. A nonpositive shortage costs zero. Otherwise `score`
returns the lowest exact cost in cents of any mix of packs covering the
shortage. The second stage rounds this cost up to a multiple of 25 cents.

For example, 600 grams for four servings scales to 900 grams for six.
With 100 grams in stock, two 400-gram packs at 119 cents each cover the
order. With 99 grams in stock the cheapest choice is a 1000-gram pack at
245 cents. The two exact costs both produce a 250-cent budget.

## Why a small table covers every quantity

Divide both pack weights by their greatest common divisor. Call the new
weights s and b, with prices p and q respectively. Round the positive
shortage up to a whole number d of these common units. Every pack mix
has an integral weight in this scale, so rounding preserves feasibility.

The large pack costs less per gram for every catalogue entry. Exchanging
b small packs for s large packs preserves weight and reduces cost. An
optimum therefore uses at most b minus one small packs. The direct scorer
checks the all-large purchase and up to s smaller counts of large packs,
filling any remainder with small packs. Reducing the large count further
would require at least b small packs.

The specialist solves the same problem bottom up. Let F(d) be zero for
nonpositive d. For positive d the first pack in any purchase gives the
recurrence

    F(d) = min(p + F(d - s), q + F(d - b))

Above the limit (b − 1)s, small packs alone cannot form an optimum.
Consequently F(d) equals q plus F(d − b) there. One integer division
determines how many large packs to remove to reach the table. The
specialist builds 305 positive entries across all eight staples in
each call. It keeps exact and rounded costs. For a large request it
adds the bulk cost before rounding. Two 205-cent packs need a 425-cent
budget. Rounding each pack separately would raise that to 450 cents.

## Transfer and limits

A runtime could cache a pure inner calculation after normalization.
For the first ordinary stream, 4014 distinct packed requests produced
3698 positive shortages with only 166 distinct inputs to the pack
calculation. The first bulk stream had 4032 distinct requests and 496
different positive price inputs. These counts include all frames.
A cache keyed on the original request would miss much of that repetition.

A general cache must include the pricing terms or invalidate entries when
they change. Reducing the quantity by whole periods additionally requires
the exchange proof. Limited stock at the shop, per-order promotions or
different unit pricing could invalidate it. Nearly coprime large weights
can also make the table costly to build for a short job.

Run `python3 -B check.py` to verify both seeds, every frame, repeated
quotes and retained replies. The independent calculation enumerates every
possible large-pack count through the all-large purchase. Boundary tests
cover both sides of each common weight cut and several extra periods.
