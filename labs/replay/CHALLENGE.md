# How much of a week should one correction invalidate?

For 96 isolated inventory corrections, a local segment tree beat a direct scan by **8.00× including setup**. With eight complete rewrites the same index took **0.6142 ms** against **0.3262 ms** for scanning. Even a policy that discards the index on large edits lost when the edits kept switching size.

Run beside [replay.py](replay.py) with Python 3.10 or later and its standard library.

```sh
python3 -B challenge.py
python3 -B challenge.py --jsonl
```

The second command emits one JSON object per workload. Each method has five rows. The four times in each row are setup, first report, warm sequence and total, all in nanoseconds.

## One report, four graph layouts

A generated week has 1,008 ten-minute changes in stock, with morning deliveries and outbound demand. The report gives final, lowest and highest balances starting at zero. Chronology matters. For adjacent blocks with reports `[t, lo, hi]` and `[u, a, b]`, the combined report is

```text
[t + u, min(lo, t + a), max(hi, t + b)]
```

Every prefix either lies inside the first block or includes it and a prefix of the second. This proves the formula for any grouping. Including the empty prefix makes zero padding safe.

Each session starts with empty in-memory SQLite and uses update mode. Equal slot values can share records. One changed slot still leaves 1,008 input digests to hash at the per-slot root. A day groups 144 slots and reduces seven summaries. An eight-hour shift groups 48 and reduces 21. Whole-week replay has one node. Packed inputs use signed 64-bit words with byte order in the operation version. All totals use Python integers.

## Results for 96 distinct point corrections

Five randomized rounds on CPython 3.15.3. Columns are separate wall-time medians in ms. Setup includes copying inputs, creating stores and planning graphs. First includes building any eager index. Warm covers every edit through reading the report. Total spans setup through the last read. Fixture generation, validation and teardown are excluded.

| Method | Setup | First | Warm | Total |
|---|---:|---:|---:|---:|
| per-slot | 6.9767 | 1.4349 | 25.2252 | 33.3619 |
| week-json | 0.2628 | 0.1164 | 21.6154 | 21.9734 |
| shift-json | 0.4299 | 0.3258 | 6.4252 | 7.4330 |
| week-bytes | 0.1929 | 0.0701 | 4.9994 | 5.3411 |
| day-bytes | 0.2090 | 0.1358 | 4.0935 | 4.4150 |
| shift-bytes | 0.3037 | 0.2598 | 5.3281 | 5.9122 |
| direct | 0.0069 | 0.0248 | 2.1115 | 2.1555 |
| memo | 0.0248 | 0.0328 | 2.7730 | 2.8305 |
| index | 0.0054 | 0.0596 | 0.2048 | 0.2698 |
| lazy | 0.0059 | 0.0232 | 0.2519 | 0.2805 |

Paired ratios divide the baseline time by each method’s time within a round, then take the median. Daily replay beat packed weekly replay by **1.28× warm** and **1.24× overall**. The local index beat direct by **10.40× warm**. It rescans a 16-slot leaf and recomputes six ancestors for one correction. Local methods provide no persistent replay or graph validation.

## When the winner changes

| Total ms | Eight full rewrites | Each rewrite followed by one point edit | 48 redo and undo pairs |
|---|---:|---:|---:|
| week-bytes | 0.8385 | 1.2390 | 1.7879 |
| day-bytes | 1.7879 | 2.0703 | 2.0102 |
| direct | 0.3262 | 0.5181 | 2.0576 |
| memo | 0.5595 | 0.7065 | 0.3535 |
| index | 0.6142 | 0.6476 | 0.2362 |
| lazy | 0.3370 | 0.7808 | 0.2578 |

The lazy policy scans initially, drops the tree at 63 or more assignments and builds it for a small patch. Alternating sizes force repeated rebuilds. Memo retains every distinct packed week as a key. It benefits from revisits and spends 782,208 bytes on key contents alone for the 97 distinct weeks.

The same tree works for any ordered sequence with a fixed-size associative summary. With constant-time joins and leaf width `w`, a point edit costs `O(w + log(n/w))` for `n` entries. A rebuild costs `O(n)`. The number of edits between rebuilds determines whether the index pays for itself.

An independent cumulative sum checked all 11,000 timed reports, plus ragged groups, reversals and totals outside signed 64-bit range. In separate runs on CPython 3.13 and 3.14, point edits again favored the index and full rewrites favored scanning. Times depend on the machine and workload.

The [telemetry benchmark](SUMMARY.md) also reproduced all published work counts. An eight-round rerun gave a paired **4.07×** direct-to-update ratio. Its expensive compression makes reuse more rewarding than these inexpensive scans.
