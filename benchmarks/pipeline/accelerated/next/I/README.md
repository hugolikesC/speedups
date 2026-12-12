# Electricity meter reports

`stream.cases(seed)` supplies two synthetic feeds. Each entry contains a tuple of labels, a list of complete value tuples and a writer factory. Construct the writer once with the labels and pass each tuple to `encode`. The result is a fresh, immutable ASCII JSON report with one final newline.

## Rolling consumption

A workshop reports the last 24 hours of consumption every five minutes. The newest interval is `age.0000m` and the oldest is `age.1435m`. Each reading counts 100 Wh meter ticks. A compressor cycles throughout the day and production equipment runs from 06:00 to 22:00. Fractional ticks carry forward.

The simulated five-minute average stays below 10,800 W. Since 1,200 W for five minutes gives 100 Wh, each bin has at most nine ticks even with carry. One new interval shifts all 288 readings by one position.

`HistoryWriter` **requires integers from 0 to 9**. It translates the tuple to ASCII digits in bulk. With equal quoted label widths the digits occupy one evenly spaced column in a byte array. A single extended slice assignment replaces that column. For unequal widths the writer uses precomputed digit positions. It copies the array to bytes on every call. The producer must enforce the range. A larger reading would need a different layout.

## Tariff ledger

Thirty-two submeters send half-hour readings through two gateways. Each gateway posts sixteen readings, triggering one report. Every meter has a separate energy and charge register for each tariff. A 100 Wh tick is posted to the band in which it occurs.

| Band | Half-hour intervals starting in | Illustrative cents per kWh |
|---|---|---:|
| Night | 22:00–06:00 | 12 |
| Shoulder | 06:00–16:00 and 20:00–22:00 | 20 |
| Peak | 16:00–20:00 | 32 |

Energy counts are in tenths of a kWh and charges in tenths of a cent. `LedgerWriter` accepts plain integers from −10¹⁸ through 10¹⁸. One gateway posting affects a contiguous group of 32 fields in label order. The writer compares each group by value, formats changed groups with decimal placeholders and joins all six groups on every call. It retains only the current group values and their encodings. No posting order or monotonicity is required.

## Checks and limits

Both writers accept 4 to 800 distinct plain string labels of up to 2,048 code points. They sort raw labels before JSON escaping and prepare a permutation only for unsorted layouts. The generated layouts are sorted. Each report must supply a plain tuple of the corresponding length and valid field types.

Run with Python 3.10 or later and the standard library.

```sh
python3 -B -bb check.py
```

| Feed | Seed | Frames | Fields changed between frames | Total bytes |
|---|---:|---:|---:|---:|
| Rolling consumption | 1 | 96 | 23,349 of 27,360 | 442,560 |
| Rolling consumption | 2 | 96 | 23,712 of 27,360 | 442,560 |
| Tariff ledger | 1 | 96 | 2,532 of 18,240 | 454,269 |
| Tariff ledger | 2 | 96 | 2,552 of 18,240 | 454,912 |

The checks verify window alignment, tariff boundaries and complete output bytes against `json.dumps` in both directions. These examples omit taxes, fixed fees, demand charges and changes in local clock time.
