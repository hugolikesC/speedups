# Batch intake for a label printing shop

Four terminals submit manufacturing orders for sheet and roll presses.
Each order specifies a quantity in labels or packs and the layout of a
press run. The planning system needs the number of labels ordered, sheets
to issue, roll length to issue in whole millimetres and surplus good labels.
It returns those four integers per order, in arrival order. The unused
stock quantity is zero.

## Input

`cases(seed)` returns two batches called `ordinary` and `adverse`. Each
batch consists of a tuple of rows and an empty request tuple. Each row
contains twelve integers in this order.

| Position | Meaning |
|---|---|
| 0, 1 | Terminal number and order sequence at that terminal |
| 2 | Positive order quantity |
| 3, 4 | Unit flag, 0 for labels or 1 for packs, and labels per pack if packed |
| 5, 6 | Media flag, 0 for sheets or 1 for roll stock, and labels across |
| 7, 8 | Rows per sheet and setup sheets discarded before production |
| 9, 10 | Roll pitch and its unit, 0 for tenths of a millimetre or 1 for thousandths of an inch |
| 11 | Roll leader discarded at setup, in whole millimetres |

Pack sizes, layout dimensions and pitch must be positive when used.
Setup quantities are nonnegative. The terminal's pitch unit can remain set
on sheet orders. The other unused measurements are zero. Identifiers
preserve traceability in the input and do not affect stock requirements.

## Calculation

`compute(row)` rounds up to whole production sheets or full rows across
the roll. Pitch includes the gap between rows. Roll length rounds up once
after multiplying by the number of rows. Setup stock produces no usable
labels. For example, seven labels at two across require four rows. A pitch
of 1,000 thousandths of an inch gives 101.6 mm of good web. A 25 mm leader
brings the issue quantity to 127 mm. The answer is `(7, 0, 127, 1)`.

The hand implementation `special(rows, requests)` uses integer division
and remainder on the negative quantity. The quotient is the negative
number of full production units needed and the remainder is the surplus.
It performs one pass with constant working space apart from the output.
Each order runs independently. The model excludes shared setups, stock
availability, defects during production and partial final rows.

## Batches and checks

Each terminal contributes 80 to 120 orders. The ordinary batch concatenates
terminal uploads using standard quantities and layouts. The adverse batch
interleaves the same queue sizes one ticket at a time and varies custom
quantities, layouts, pitches and leader lengths. The four terminals cover
both quantity modes paired with both pitch units.

Run `python3 -B check.py` here with CPython 3.10 or later. It checks both
implementations against a rational arithmetic reference for seeds 1 and 2,
hand-calculated orders, unit equivalence and rounding boundaries.
