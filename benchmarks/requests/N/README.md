# Recipe quotes and bottling orders

These two synthetic planning histories test whether work survives a change in
stock, demand or formulation. Run `python3 -B -bb check.py` with Python 3.10+
and the standard library. Both scripts can move together to another directory.

`workload.cases(seed)` returns two entries. Each contains the initial input tuple,
the number of questions, a pure `compute(q, read, ask)` function and 96 frames.
Apply every edit in a frame before answering its ordered tuple of question IDs.
An empty request still updates the inputs. IDs can repeat when a detail view
and its summary show the same value. A local seeded generator uses only
`Random.random()` to draw bounded choices.

## Kitchen quotes

A kitchen compares 32 independent four-ingredient recipes against a common
stock snapshot. A rotating page shows prices and availability for 24 recipes.
One card expands into ingredient detail. Stock counts change one lot at a time,
with occasional edits to prices, usable yields and portion targets. There are
464 inputs, 528 questions, 6,088 requests and four updates with no requests.

A recipe rounds its portion target up to whole batches. Each ingredient has a
preferred lot and an approved alternative. A single lot must cover the full
line. If the preferred lot falls short, the calculation checks the alternative.
A missing stock count makes that lot unavailable. Usable grams equal gross
stock times the usable fraction, rounded down. The selected lot's required
gross grams round up, then its cost at the quoted cents per kilogram rounds
up to whole cents. An unfillable line gives the whole recipe a `None` price.

| Questions | Answer |
| --- | --- |
| 0–47 | Usable grams per lot |
| 48–79 | Batches per recipe |
| 80–207 | Usable grams needed per line |
| 208–335 | Chosen lot ID or `None` |
| 336–463 | Line cost in cents or `None` |
| 464–495 | Recipe quote in cents or `None` |
| 496–527 | `listed`, `substitute` or `blocked` |

The four lines use separate ingredient families. Quotes share no reservations.
Lot zero is valid. A change of lot can leave the price unchanged while moving
the dependency to a different price slot.

## Bottling orders

A bottler refreshes forecasts, finished stock, tank levels and material stocks
for 24 blends in six families. Each review considers one family. Most also
request pooled purchases, sometimes with projected leftovers. Some blends
pause each day. Yield estimates and approved concentrate variants change on
staggered schedules. There are 290 inputs, 207 questions, 3,768 requests and
three updates with no requests.

Each blend ships in 250, 500 and 1,000 mL bottles. Subtract finished stock per
size and round positive deficits up to cases of 24, 12 or 6 bottles. Pool those
fill volumes by blend before subtracting ready liquid in its tank. Each new
batch uses 60 L of inputs and yields 51–60 L of usable product after losses.
An idle blend requires no concentrate. An active one uses the dose for its
approved variant and takes the balance from the common base. Material demand
is pooled **before** subtracting stock and rounding purchases to whole packs.

| Questions | Answer |
| --- | --- |
| 0–71 | Bottles to produce by blend and size |
| 72–95 | Fill volume in mL by blend |
| 96–119 | Batches by blend |
| 120–143 | Concentrate ID or `None` |
| 144–167 | Concentrate volume in mL by blend |
| 168–180 | Pooled mL for 12 concentrates and one base |
| 181–193 | Purchase packs per material |
| 194–206 | Leftover mL per material |

Each plan uses an independent snapshot. Leftovers are projections. Neither
production nor purchases automatically update the next plan's inventory.

## Checks and interpretation

| Case | Seed | Reached pairs | Input changes | Answer changes |
| --- | ---: | ---: | ---: | ---: |
| Kitchen | 1 | 30,549 | 157 | 765 |
| Kitchen | 2 | 33,627 | 157 | 880 |
| Bottling | 1 | 15,369 | 17,828 | 16,274 |
| Bottling | 2 | 15,369 | 17,834 | 16,461 |

Reached pairs count distinct questions needed per frame, summed over the
history. Changes compare adjacent post-edit snapshots over 95 transitions,
including silent updates. Answer changes cover all possible questions, even
those outside the view. Fewer than 2% of those answers change in the kitchen
and more than 82% change in bottling. These counts describe reuse potential.
They do not measure elapsed time or establish a speedup.

The check compares a fresh recursive evaluation against independent full
calculations. It counts reached pairs before checking dormant questions,
validates types, ID ranges and depth, and checks material conservation. Small
extra probes verify that equal-price substitutions redirect reads, a blocked
line reads no price and a one-millilitre tank shortfall can activate a batch.
