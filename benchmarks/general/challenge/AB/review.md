# Filtering group searches with a byte column

The submitted method avoids maintaining a full reverse index. This transfers
to online queries with stable row positions, explicit edits and a small set
of repeatedly queried groups. Its main weakness is discovery. Each miss
on a small group scans the labels again. The rotating-topic job pays for
32 complete scans because no target recurs.

The challenger packs one low byte per initial label, using a temporary
eight-byte representation for signed 64-bit labels and an integer fallback
otherwise. A native byte search finds candidates. Full integer equality
is mandatory. On first use, merge the untouched matches into the set of
rows moved to that label. Later edits patch the sets. A row ever moved
stays in the overlay even if it returns to its initial group. This prevents
stale membership from reappearing. Sort current members for notifications
and inventory quotes. Dispatch compares distance and row index directly.

| Job | Initial label positions scanned by the submission | Challenger full-label candidates, seeds 1 / 2 |
|---|---:|---:|
| Notifications | 9,216 | 46 / 52 |
| Inventory quotes | 6,144 | 48 / 35 |
| Dispatch | 9,216 | 44 / 49 |
| Rotating topics | 98,304 | 565 / 553 |

The challenger also converts all 3,072 labels once and searches the same
number of byte positions as the submitted label scans. These counts alone
cannot predict elapsed time. If labels share a low byte, every row becomes
a candidate and the Python loop can dominate. Setup may outweigh savings
on a few queries. Sets retain up to N row positions plus metadata for each
distinct queried label. Sorting dense groups can be costly even when the
first lot would fill an order. The submitted cache has a tighter space bound.

Run `python3 -B check.py path/to/trial.py` against the reviewed source.
The two numeric columns printed after each case are the number of distinct
targets and the number of full-label candidates.
