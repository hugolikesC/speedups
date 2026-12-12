# Resource quotes after edits

[`cases(seed)`](cases.py) yields two reproducible streams in a fixed order. All data is invented. Each frame supplies a complete edit dictionary and a list of request IDs. Apply every edit before answering the list. A value of `None` removes a key. Quotes describe independent options on that snapshot. Accepting a shipment or booking would require a separate edit.

| Stream | Frames | Standing IDs per frame | New IDs per frame | Total calls |
|---|---:|---:|---:|---:|
| `p-stock` | 26 | 96 | 40 | 3,536 |
| `p-booking` | 48 | 4 | 36 | 1,920 |

## Shelf replenishment

Each site and product pair asks how much of its shortage one depot could supply. The planner considers two depots and an optional substitute. A depot can ship up to 24 units. Urgent lines can draw down safety stock. Larger shipments win, then the requested product, then the nearer depot. The search can stop when one depot covers the shortage. The result is `depot/product/quantity`, integer zero for no shortage or `None` for no offer.

Edits affect local counts, depot inventory, capacity, urgency, substitutes and routes. A standing line can start reading a different set of keys after an edit.

## Dock appointments

Eight depots have four doors each. Each occupied quarter hour sets one bit in a 48-slot calendar. Five bytes describe the site, chilled flag, earliest slot, duration and allowed delay. Doors close for maintenance and reopen with updated calendars. The earliest feasible start wins, with compatible door order breaking ties. The result is `site/door@slot` or `None`.

Four pending loads each receive three revised arrival estimates. Every wave also introduces 36 distinct jobs and removes the preceding wave's temporary records. **90% of calls use IDs that occur only once.** Their job requirements are sampled without replacement.

## How much work could be skipped?

A trace consists of the request ID and all ordered key and value pairs read during evaluation. A general method with an opaque callback needs at least one evaluation per distinct trace. Otherwise a second legal callback could change its answer only on that trace. Every evaluation the method made would look identical, yet a required answer would differ.

The first booking read gives the job record. The 1,728 new records and four versions of each pending job alone force at least 1,744 evaluations. With seed 0, including calendar changes raises this to 1,800. At most 120 of 1,920 calls can be skipped on that stream. This bound gives no timing guarantee.

## Check

Run in this directory with Python 3.10 or newer and the standard library.

~~~sh
python3 -B check.py
~~~

The [checks](check.py) independently search shipment quantities and individual time slots for every request across three seeds. They verify output types, ID frequencies, record expiry, tie rules, closure handling and replay from recorded reads.
