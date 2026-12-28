# Screen packed records with one temporary byte column

A short watch list can select records from a large frame without decoding
every ID or keeping an index of past IDs. Copy one byte per row into a
bounded column, translate it to candidate flags and check full IDs only
at flagged positions. Discard the column immediately.

## Contract

`select(data, stride, keys)` takes a packed `bytearray` of whole records,
a positive byte stride and a tuple of watched byte strings. IDs occupy
the first `w` bytes of each record, with one common width from 1 to
`stride`. The buffer stays unchanged during the call. Return an ordered
tuple of owned, immutable copies of the complete matching records.
Duplicate keys have no extra effect. Repeated records survive. Empty
input or an empty watch list yields `()`.

For example, `select(bytearray(b"aa1bb2aa3"), 3, (b"aa",))` returns
`(b"aa1", b"aa3")`. IDs, row positions and watched keys can all change
between calls. No state about them survives.

This applies to selecting picked instances from a renderer's transform
buffer, routing conveyor scans for tracked shipments and extracting events
for selected tracks in a music editor. Each requires already packed rows
and exact byte equality. Packing Python objects solely to run this filter
would require charging that conversion. The caller supplies the watch list.

## Selection and fallback

For up to eight keys, first try the last ID byte on 256 rows. Build a
256-byte table marking every watched value at that position. A strided
slice gathers the column. Translation maps each byte to zero or one.
If more than 1 in 16 rows pass, try the first ID byte if different in
position. If neither works, compare complete IDs directly. Reuse the
accepted pilot flags. Continue with the same table in blocks of at most
2,048 rows. A dense block switches to direct checks from its first row
through the end. Smaller frames go directly to exact checks. More than
eight keys use a set of watched IDs. These cutoffs are heuristics.

A matching ID necessarily has a marked byte. Each candidate gets an exact
`startswith` check at the record boundary. Increasing flag positions and
disjoint blocks preserve order. A rejected block emits nothing before the
retry. A poor projection can waste work but cannot drop matches.

## Work on identical outputs

Run `python3 -B experiment.py` and `python3 -B check.py` with Python 3.10+.
All methods validate the same keys and materialize the same ordered output.
The churn case has four frames of 8,192 distinct 16-byte IDs, 32 bytes per
record and four watched IDs per frame. It reassigns IDs every frame, replaces
the namespace every other frame and changes the watched positions. All
four methods return 16 records totaling 512 bytes.

| Churn, 32,768 rows | Python row visits | ID conversions | Tuple prefix tests | Temporary byte writes | Peak temporary payload |
|---|---:|---:|---:|---:|---:|
| Convert ID and probe set | 32,768 | 32,768 | 0 | 524,288 | 16 |
| Direct tuple prefix test | 32,768 | 0 | 32,768 | 0 | 0 |
| Scalar last-byte filter | 32,768 | 0 | 512 | 1,040 | 256 |
| Temporary column | 512 | 0 | 512 | 66,576 | 4,352 |

The set took 16 key inputs across four builds and one hash lookup per
conversion. The scalar filter read one ID byte and one table entry per
row. Each filtered method built four tables with 16 marks in total.
The column method made 20 strided slices and 20 flag arrays, each kind
totaling 32,768 bytes. Translation reads each column byte and consults
the table. Counting scans all 32,768 flags. The 532 single-byte searches
span another 32,768 flag positions, including the final search per block.
Thus the 512 Python visits still require linear native work.

| Other frames, 8,192 rows each | Tables | Rows projected | Python visits | Temporary byte writes | Output bytes |
|---|---:|---:|---:|---:|---:|
| Little-endian IDs, second pilot needed | 2 | 8,448 | 128 | 17,416 | 128 |
| Both edge bytes constant | 2 | 512 | 8,192 | 1,544 | 128 |
| Dense byte values after pilot | 1 | 2,304 | 7,937 | 4,868 | 128 |
| All rows selected | 2 | 512 | 8,192 | 1,544 | 262,144 |
| 64 keys, set fallback | 0 | 0 | 8,192 | 131,072 | 2,048 |

## Accounting and limits

For `P` projected rows including rejected probes, `T` tables and `A` marks,
temporary payload writes are `2P + 256T + A` plus converted ID bytes.
This counts actual bytearray slice and translation destinations, table
zeroing and stores, and explicit copies from views. Output copies are
separate. Peak working payload for screening is one table plus two blocks.
These counts exclude object headers, references, set storage, native
temporaries and allocator behavior. They do not measure memory bus traffic.
One tuple prefix test can inspect up to all watched keys. The set path
retains up to one reference per distinct watched ID plus its hash table.

For `n` records and `k` keys with `1 <= k <= 8`, at most `n + 256`
bytes are projected, at most `n` flag positions are searched and at
most `n` exact tests occur. Worst-case time is O(n k w + output bytes)
with bounded working space outside inputs and results. The set fallback
instead converts and hashes each ID and uses O(k + w) working space.

Without the set fallback, the column writes fewer temporary bytes than
converting every ID when `2P + 256T + A < w * rows`. Against direct checks,
avoided Python visits and prefix tests must pay for projection, translation,
counting, searches and table setup. Against the scalar filter in churn,
only the row loop shrinks. Even four matches among 8,192 distinct padded
IDs can waste both probes. Direct comparisons then do less work. Large
strides can also touch a cache line per row just to extract a byte.

This combines familiar column projection, batch filtering, exact candidate
verification and late materialization. The experiment measures work counts
only. It makes no novelty or elapsed-time claim.
