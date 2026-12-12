# Inventory cost cards and replenishment sheets

A buyer checks supplier quotes for individual products, then works through
a larger standing order. Both views supply complete value tuples on every
refresh. The JSON writer receives no edit list or advance information.

| Case | Labels | Frames | Scalar values | Reply bytes, seed 1 | Reply bytes, seed 2 |
| --- | ---: | ---: | ---: | ---: | ---: |
| `j-supplier-bids` | 8 | 180 | 1,440 | 30,129 | 30,105 |
| `j-replenishment` | 256 | 112 | 28,672 | 820,639 | 819,549 |

The first view cycles through three supplier bids for each of 60 scanned
products. Carton size, quoted price, currency and freight can all vary.
Across seeds 1 and 2, 285 of 358 transitions changed seven or eight fields.

The second view covers 32 lines over 14 stock checks. The buyer adjusts
carton counts and prices, receives a replacement quote before freight is
confirmed, removes an order line by setting its count to zero and reviews
the result again. Of 222 transitions, 196 changed at most one line. A full
recount changed 31 lines in one seed and 27 in the other.

## Run

Use Python 3.10 or later with the standard library.

```sh
python3 -B -bb check.py
```

```python
from stream import cases

names, frames, writer_factory = cases(1)["j-replenishment"]
writer = writer_factory(names)
first = writer.encode(frames[0])
second = writer.encode(frames[1])
```

Each reply is immutable ASCII bytes containing a compact JSON array of
label and value pairs sorted by the original labels, followed by one newline.

## Schema and pricing

Labels are distinct strings. In ascending label order, each group of eight
positions describes one line. Sheet labels carry a prefix such as `sku-001/`.

| Field | Value |
| --- | --- |
| `currency` | Exactly three uppercase ASCII letters |
| `discount_cents` | Discount amount or `None` |
| `freight_cents` | Freight charge or `None` |
| `line_cents` | Total including freight or `None` |
| `pack_cents` | Quoted carton price or `None` |
| `pack_count` | Number of cartons |
| `pack_units` | Units per carton |
| `subtotal_cents` | Carton price times count or `None` |

The writer accepts plain integers from −10¹⁸ to 10¹⁸, excluding booleans.
Any of the five money fields can independently be `None`. A missing amount
becomes JSON `null`. Zero stays numeric. The writer assumes validated inputs
and inserts the currency directly between quotes, so arbitrary text in that
position is outside its schema.

Generated prices are nonnegative and use each supplier's currency. At ten
cartons or more, round the discount half up to whole cents. Freight is
waived at a discounted subtotal of 40,000 cents or more. Below that point,
pending freight leaves the total unknown. A zero count gives zero cost even
when the quote is missing. The data are synthetic and omit taxes and
conversion to a common currency.

## Writer and checks

The factory sorts raw labels, handles any input permutation and escapes
the labels once. The card formats one line directly. The sheet compares
four-line sections by value. Only a changed section needs individual row
comparisons. Changed rows get new byte fragments. One join creates the
complete reply, and unchanged sheets return the previous immutable bytes.
Storage is proportional to the current sheet and reply size. Every refresh
can still require scanning the entire tuple. Broad updates can also require
reformatting every line.

`check.py` reconciles costs and compares complete replies with the standard
JSON encoder in both directions through the frames. It also checks all
32 combinations of absent amounts, signed integer limits, reordered inputs,
Unicode and escaped labels, partial final sections, reversions and retained
replies. The counts above describe the inputs and encoded sizes. No stream
timings are reported.
