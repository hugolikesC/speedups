# Live prices for custom flyers

Each edit refreshes six price cards in ascending pack size. The shop has
one active price book for the whole session. A match returns the first
row index so the storefront can display both the pack price and dispatch
estimate. A missing offer returns −1 and the card shows unavailable.
Repeated selections produce repeated replies in request order.

## Menu and offers

Rows contain seven integers in this order.

| Field | Meaning |
|---|---|
| Size | Format code 0 through 4 |
| Paper | Stock code 0 through 3 |
| Finish | 0 plain, 1 satin, 2 raised gloss |
| Back | 0 front only, 1 both sides |
| Run | Codes 0 through 5 mean 25, 50, 100, 250, 500 and 1000 copies |
| Price | Total pack price in cents |
| Dispatch | Lead time in business days |

The first five codes identify a menu position. Its key is
`144 * size + 36 * paper + 12 * finish + 6 * back + run`.
Any signed request outside 0 through 719 misses. Position 27, for
example, selects format 0, paper 0, raised gloss, front only and 250
copies. Position 26 is unavailable because raised gloss requires at least
250 copies.

The generator builds 600 regular offers with a setup charge and a per-copy
charge. A featured format and stock get 30 additional discounted offers
ahead of their regular counterparts. The promotion takes precedence by
row order. The price book contains the raw option codes and quote details.

## Sessions and baseline

The seed selects the featured format and stock, alternative options and
setup charge. Both sessions use the same snapshot. The ordinary session
starts at the featured offer, changes one option at a time and revisits
a finish. Eight panels yield 48 requests, including three unavailable
packs. The adverse session compares three formats, two papers and both
side settings while keeping raised gloss selected. Half of its 72
requests have no offer.

`special` builds a fresh 720-entry direct address table. It writes rows
in reverse order so that the earliest index wins even if a later price
is lower. For N offers and Q requests the work is O(720 + N + Q), with
720 auxiliary slots and Q output indices. This relies on a fixed, compact
menu. Changes to the catalog between edits require a new snapshot.

Run `python3 -B check.py` in this directory with Python 3.10 or later.
The checks decode keys independently, scan in priority order and cover
both seeds, all menu positions, out-of-range requests and duplicate offers.
