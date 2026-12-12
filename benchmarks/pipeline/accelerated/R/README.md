# Packing scanner reports

A packing station emits a receipt for a single order line. A supervisor display shows the latest receipt at each bay. Both receive complete tuples, including the data that stayed the same.

`stream.cases(seed)` returns two entries. For each `(names, frames, writer_factory)`, create `writer = writer_factory(names)` once and call `writer.encode(values)` for every tuple in `frames`. Each reply is a complete compact JSON array of label and value pairs, sorted by the original labels, ASCII escaped and terminated by one line feed.

## The two streams

* **packing-scans** has 168 receipts with 12 fields each. New order references, observed items, weights and notes arrive together. A line can have a shortage, a wrong item, damaged goods, a partial pick or a scale hold.
* **packing-bays** has 144 snapshots of 16 bays. Most updates affect one bay. A burst updates four neighbouring bays and periodic heartbeats repeat the whole display. A line can be completed, a hold cleared or a bay emptied before its next order.

## Row schema

The following fields occur in order, repeated once per bay with a zero-padded bay prefix on display labels.

| Position | Field | Meaning |
| ---: | --- | --- |
| 0 | accepted | At least one unit was accepted |
| 1 | fragile | Extra handling is required |
| 2 | hold | Manual review is required |
| 3 | item | Observed stock code, absent if nothing was found |
| 4 | line | Line number within the order |
| 5 | missing | Required stock code while the pick is short |
| 6 | note | Handling instruction or diagnostic |
| 7 | order | Order reference, keeping leading zeros |
| 8 | packed | Units packed so far |
| 9 | print-label | Complete and clear to label |
| 10 | required | Units requested |
| 11 | weight-g | Packed mass in grams |

The four decisions at positions 0, 1, 2 and 9 are integer 0 or 1. Positions 3, 5, 6 and 7 accept any string or `None`. The remaining positions accept plain integers from −10¹⁸ through 10¹⁸. Strings and distinct labels can have up to 2,048 Unicode code points. The writer relies on this positional schema and accepts independent decisions. The simulated records impose additional business rules. An empty bay has zero numbers and absent text.

## Writer

The supplied labels are already in Unicode sort order. For each bay the constructor quotes them with `json.encoder.encode_basestring_ascii`. It prepares eight possible openings for the three leading decisions and two fragments for the print decision. Encoding selects the matching fragments, quotes the four optional strings with the same JSON primitive and renders remaining integers in decimal. A missing string emits `null`, distinct from both an empty string and the text `"null"`. Unsorted labels use a precomputed permutation and the standard JSON encoder.

Receipts are formatted afresh. The display first compares groups of four bays against the last snapshot by value. Inside a changed group it regenerates only unequal bay fragments. It joins the ASCII fragments once when anything changes and returns the previous immutable bytes on a heartbeat. Each writer retains only the current groups, fragments and complete reply. Comparing the groups still inspects a full tuple, and changed displays still copy the entire output. Dense changes reduce the benefit.

## Check

Run `python3 -B check.py` with Python 3.10 or later. The check compares every reply with a fresh standard-library encoding in both directions using independent writers. It also exercises all decision combinations, integer bounds, optional fields, controls, Unicode, unpaired surrogates, unsorted labels and changes across group boundaries.

| Stream | Seed | Changed fields between frames | Rows to format including initialization | Total bytes |
| --- | ---: | ---: | ---: | ---: |
| Scans | 1 | 1,508 / 2,004 | 168 / 168 | 36,240 |
| Scans | 2 | 1,531 / 2,004 | 168 / 168 | 36,440 |
| Bays | 1 | 927 / 27,456 | 157 / 2,304 | 711,854 |
| Bays | 2 | 941 / 27,456 | 157 / 2,304 | 716,409 |

Both display streams have 23 unchanged snapshots after initialization. The counts describe synthetic inputs and output size. They give no elapsed-time comparison.
