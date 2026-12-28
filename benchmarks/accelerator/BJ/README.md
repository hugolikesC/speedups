# Offline paint search in a hobby shop

A shopper compares a reference colour with model paints in a local catalogue.
The display keeps the chart in its original order and puts a match badge on
each visible swatch. Four pinned products also appear at the front. A pinned
product can occur again on the chart and needs a badge in both places.

## Data and rules

Each product is a packed integer. Bits 0–23 hold RGB as `0xRRGGBB`, bits
24–25 select one of four finishes, bit 26 records shelf availability, and
bits 27–30 select a price line. Within a line every shade costs the same.

The fields `line00` through `line15` and `budget` are prices in cents
from 0 through 65,535. The other fields are a 24-bit RGB `sample`, a
four-bit `finishes` mask and a binary `stock_only` switch. Each frame
applies all field replacements before reading the products.

A disabled finish, unavailable stock when required, or a price above the
budget gives score −1 and badge 0. Otherwise the score is the sum of
squared RGB channel differences weighted by 3, 4 and 2 respectively.
The badge is 5, 4, 3 or 2 at weighted root mean square errors up to
8, 20, 40 or 80, and 1 beyond that. Comparing the squared error with
nine times each squared cutoff avoids rounding. This is a colour browsing
heuristic. It does not predict the appearance of dried paint.

## Two shopping sessions

Each session has 28 frames. In the ordinary session a shopper compares a
chart of 192 products with two successive reference colours. Most positions
stay put while a few products are exchanged, prices are revised or the
shopper changes filters. In the adverse session the shopper moves the
sample picker across an image and opens different charts of 160–224
products. Both sessions use the same badge rules.

## Reuse and its limits

Only 128 combinations of line, stock and finish exist. The specialist
evaluates visibility once per combination when settings change. For
example, reducing a line price from 500 to 490 cents under a 550-cent
budget leaves that line's visibility unchanged.

The first page for a sample is evaluated directly. If a later page needs
an identical sample, the specialist can index the previous page's badges by
product and group the keys by visibility class. It discards a class's
cached badges only when that class switches visibility. The next request
for an evicted or unseen product computes its current badge. Reordering
products or repeating one requires no special position bookkeeping.

This is exact because the settings affect a product only through its
visibility bit and the sample. A changed sample discards the index.
The same technique can apply when a runtime can prove that a small set
of input classes shares a predicate and that the remaining computation
depends on separate inputs. Comparing the predicate results can then
avoid invalidating dependants on every change to a raw field.

Run `check.py` for fresh evaluation, independent decoding and checks of
all 128 classes. It also derives the following distance counts from visible
products, sample changes and cache membership.

| Session | Seed | Product positions | Fresh distances | Specialist distances |
| --- | ---: | ---: | ---: | ---: |
| Ordinary | 1 | 5,488 | 2,571 | 500 |
| Ordinary | 2 | 5,488 | 1,861 | 339 |
| Adverse | 1 | 5,427 | 1,900 | 1,900 |
| Adverse | 2 | 5,580 | 1,715 | 1,715 |

Those counts omit building the visibility table, indexing, invalidation,
dictionary lookups and output construction. Changing the reference on
every page removes the distance savings. Reusing one reference across
unrelated charts can also grow the index without yielding many hits.
