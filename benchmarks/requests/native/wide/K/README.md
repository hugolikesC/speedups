# Comparing delivered prices across a supplier catalogue

A buyer compares three listings per product across 1,536 products and 48
suppliers. Each quote covers one order line shipped to one of two receiving
depots. The buyer browses 48 categories, opens comparisons for selected
products and revisits a mixed shortlist. The pinned line also appears in
the main table, so its price can be requested twice on the same page.

```python
from workload import cases, special

initial, count, compute, frames = cases(1)["supplier-quotes"]
catalogue = special(initial, count, compute)
for edits, requests in frames:
    answers = catalogue.apply(edits, requests)
```

Each batch replaces all edited inputs before answering the ordered requests.
Most updates touch a handful of fields. Eight supplier feeds revise prices,
stock and rebates. Twice, a depot switch and a refresh of all 4,608 stock
counts arrive while the buyer has no page open.

## Quote rules

A listing needs a price, enough stock, an open supplier and a route serving
the current depot. Apply the supplier rebate to the full quantity, round
once to the nearest cent with half cents rounded up, then add freight.
Choose the lowest total. Break price ties by fewer transit days, then by
earlier listing position. Zero is a valid price, freight charge or transit
time. A missing quote is `None`.

The status is `unavailable` with no eligible offer and `single offer` with
one. With multiple offers, `low stock` means the winning listing would have
less than another full order left. Otherwise the status is `ready`. Quotes
are independent estimates. They neither reserve stock nor pool freight.

## Schema

All indices start at zero. The 15,649 input slots use plain integers except
for the indicated strings and missing values.

- Product `p` starts at `10*p`. It has a quantity from 1 to 10,000 and three
  triples of supplier ID (0–47), unit cents (0–100,000,000 or `None`) and
  available units (0–1,000,000).
- Supplier `s` starts at `15360+6*s`. It has a status (`open` or `paused`),
  rebate in basis points (0–10,000), then freight cents (0–1,000,000 or
  `None` for no route) and transit days (0–365) for each depot in order.
- Slot 15,648 selects depot 0 or 1.

Of the 15,504 questions, `s`, `48+s` and `96+s` give effective freight,
transit days and 10,000 minus the rebate. All three are `None` when service
is unavailable. Product questions start at `144+10*p`.

| Offset | Answer |
| --- | --- |
| 0–2 | Delivered totals by listing |
| 3–5 | Winning slot, supplier ID and delivered total |
| 6–7 | Transit days and stock left after the proposed order |
| 8 | Premium for the next cheapest eligible listing, or `None` |
| 9 | Status |

## How reuse works

The nested callback checks transit for selection only at a price tie.
The specialist computes all ten answers for a requested stale product in
one pass over its three offers. Any local edit invalidates that product.
The specialist tracks the last effective change of each supplier and the
last check of each product. A row stays valid if its inputs are unchanged
and none of its three suppliers changed since that check. This includes
losing offers, which can become winners. A depot switch checks 48 contracts
without immediately repricing every product. Storage scales with the fixed
catalogue size.

## Check

Run `python3 -B check.py` with Python 3.10 or later. A fresh recursive memo
checks each page. At four checkpoints a separate calculation sorts eligible
listings and checks every question in reversed pages. The tests also cover
rounding, ties, zero prices, hidden corrections and changed suppliers.

| Seed | Requests | Distinct inputs read | Reached question and frame pairs | Winning slot changes |
| --- | ---: | ---: | ---: | ---: |
| 1 | 14,952 | 14,186 | 32,855 | 199 |
| 2 | 14,952 | 14,053 | 32,471 | 222 |

Each product is compared with its last observed winning slot, including
changes to or from `None`. Counts cover only the 122 generated frames and
carry no timing information.
