# Wide conditional queries in three applications

Each module exports `cases(seed)` with a single `(initial, count, compute, frames)` sample and a hand-written `special(initial, count, compute)` factory for its own schema. All three streams are synthetic. Each page applies its whole edit dictionary before returning an ordered tuple of answers, including when the request tuple is empty. Each specialist uses the fixed application rules directly, ignores the callback and retains only current values and bounded caches. These controls assume valid inputs. Supplying an arbitrary callback changes the problem.

| Module and case | Inputs | Questions | Requests, seeds 1 / 2 | Distinct questions summed over pages, seeds 1 / 2 |
| --- | ---: | ---: | ---: | ---: |
| `one.py` · `guide-localization` | 10,880 | 15,360 | 7,811 / 7,811 | 20,258 / 20,004 |
| `two.py` · `delivery-quotes` | 8,769 | 8,704 | 13,251 / 12,803 | 38,245 / 37,538 |
| `three.py` · `meter-reconciliation` | 12,287 | 8,191 | 4,840 / 4,840 | 40,757 / 44,826 |

The last column counts each question reached on a page once, including nested calls. All streams have 112 pages. Indices start at zero. Masks are integers from 0 to 255, with bit zero representing the first member. Numeric readings, quantities and charges are nonnegative integers up to one billion. All values are plain built-ins.

## Guide localization

Editors compare two markets while translations and licensing changes arrive. Each of 640 guides owns 17 inputs in order, eight titles, eight summaries and a market mask. Text fields are strings of at most 1,023 characters or `None`. A missing translation inherits through the fixed locale tree in `PARENT`. An empty string is an explicit override. Each guide has 24 questions for the eight resolved titles, eight resolved summaries and eight display cards. A disabled market or missing or empty title yields `None`. A nonempty summary follows the title after a newline.

The specialist walks the short parent chain directly. It clears just the edited guide's block of 24 cached answers. No field outside that block can use the guide. A change to one translation may clear unrelated translations of the same guide.

## Delivery quotes

A catalogue page compares charges for delivering one unit to several regions. Each of 512 products owns 17 inputs, eight on-hand quantities, eight reservations and a mask of permitted depots. The final 65 inputs hold an eight-by-eight matrix of shipping charges in cents, region first, and one mask of open depots. A lane with charge `None` is unavailable. Zero is a free shipment.

Each product has 17 questions. The first eight give available quantities at open depots before product restrictions, with reservations subtracted and a floor of zero. The ninth gives the permitted open depots with positive stock. The last eight give the cheapest eligible charge in each region or `None` if shipping is impossible.

The specialist maintains positive-stock bits separately from restrictions and opening hours. Once initialized, each stock edit updates just one bit. Charges depend only on region and the intersection of the three masks, so products share up to 256 cached answers per region. A lane edit drops just that region's table. This small table approach depends on the fixed number of depots.

## Meter reconciliation

An electricity dashboard alternates local circuit reviews with occasional network totals. A complete binary tree has 4,096 endpoints and 8,191 nodes, ordered from leaves up. The first 8,191 inputs are measurements in watt-hours. Another 4,096 are endpoint estimates. Either kind can be missing. Each node has one question. A measurement, even zero, overrides the whole subtree. An unmeasured leaf uses its estimate. An unmeasured branch adds its two children, returning `None` if either is unknown. Child indices of branch `q` are `2 * (q - 4096)` and the following index.

The specialist invalidates along the unique parent chain. Estimates covered by a live measurement need no invalidation. An authoritative parent cuts the dependency on its children. At an already uncached node, any cached ancestor must have skipped that node or previously been invalidated. This invariant holds because a calculated parent caches all children it actually consulted, and each edit removes every dependent cached answer up that chain before the next query. Even an unknown answer is cached separately from a cache miss.

## Verify offline

From this directory, use Python 3.10 or later with only the standard library.

```sh
python3 -I -B -S -bb check.py
```

The checker replays seeds 1 and 2 against a recursive per-page memo, verifies type and value equality, checks the work bounds and prints SHA-256 fingerprints over compact UTF-8 JSON containing inputs, requests and answers. It interleaves engines with swapped edit streams, covers all question IDs in both directions, checks saved replies and includes hand-calculated cases with hidden changes. It measures no elapsed times. These streams exercise particular access patterns and cannot establish performance on other applications.
