# Choosing a press sheet layout

A print shop needs an orientation and sheet count for each ticket. Production
prints a rectangular grid of identical pieces at actual size. A review proof
prints one trimmed page per sheet and reserves a strip below it for notes.

## Ticket format

Each input is a tuple of 14 signed 31-bit integers. Distances use tenths of
a millimetre. Read fields in this order.

| Index | Meaning |
|---|---|
| 0 | Mode, 0 for production or 1 for proof |
| 1 | Priority, 0 for best fit or 1 to prefer upright artwork |
| 2, 3 | Positive sheet width and height |
| 4 | Unprintable margin on each side |
| 5, 6 | Leading and trailing unprintable margins |
| 7, 8 | Positive trimmed page width and height |
| 9, 10 | Production bleed on each edge and clear gap between bleed boxes |
| 11, 12 | Proof notes height and minimum scale in thousandths, from 1 to 1000 for the scale |
| 13 | Positive number of copies in the requested mode |

Margins, bleed, gap and notes height are nonnegative. Each ticket is independent.
The requests tuple is empty. Every output is a six-integer tuple giving quarter
turns (0 or 1), columns, rows, scale in thousandths, sheets and unused positions
on the last sheet. Six zeros indicate no feasible layout.

Only the artwork rotates. Best fit maximizes pieces per sheet for production
or scale for proofs. Ties favor upright. With upright priority, rotate only
if the supplied orientation is infeasible. Production adds bleed before
counting whole pieces, leaving gaps only between neighbors. Proofs ignore
bleed and gaps, use the largest whole scale that fits and never enlarge.

For example, a printable area of 300 by 210 mm accepts four columns and
two rows of 70 by 100 mm pieces with no bleed or gaps. Turning them gives
three columns and three rows. For 17 copies the best fit uses two sheets
with one position unused. Upright priority uses three sheets with seven
positions unused.

## Workload and checks

The ordinary queue groups 192 standard orders into 16 press batches. Some
orders include a separate proof before production. The adverse queue mixes
256 custom tickets with independently varying stock, margins, artwork and
finishing settings. Both queues vary mode, priority and quantity with the seed.

The per-ticket computation reads individual fields by index. The batch
baseline unpacks each ticket once and calls the same arithmetic routines.
Both consider at most two orientations per ticket. Neither mixes orientations
within a sheet, shares sheets between orders, or accounts for finishing waste
beyond unused positions. Run `python3 -B check.py` with Python 3.10 or later.
The reference counts gaps from the first piece and searches proof scales
in descending order. Checks cover both seeds, reversed queues, restricted row
access, exact types, tight margins, orientation ties and infeasible jobs.
