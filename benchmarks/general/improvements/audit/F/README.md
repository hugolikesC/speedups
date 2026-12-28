# How discarded edits can force a new search index

A first-crossing query observes the rows present at the instant of the
request. Editing the same row many times before that request can change
the search index more than it changes the answer. Two test streams show
how this affects the translated prefix maximum method.

## Inventory revisions

Start with 256 receipts of one unit each and ask for 257. That miss
measures all rows. In each of 19 batches, revise the first receipt 32
times and then the last receipt 32 times. The increments alternate
between two and one. The final balances always match the initial
balances, though the timestamps change. After each batch ask for 255,
257, 1 and 256 in that order. The last two replies must show the new
timestamps.

The translated search keeps the leftmost and rightmost changed positions
and a bound on the scores before the rightmost change. Reversing an edit
can restore the tail offset to zero while those positions still span
the entire ledger. The target 255 equals the maximum before the last
row. It fails the strict test for translating the tail. The unchanged
prefix has length zero, so it cannot settle the query either.

The first two batches each rewrite 255 maxima. The repair loop can stop
at row 254, immediately before the last change, where the maxima agree.
The third batch encounters a repair charge of 510 against a measured
length of 256 and switches to aligned blocks. The next miss ensures all
256 leaves are present. Building the tree takes 255 joins. Every later
replacement changes the net sum at each of eight levels, adding
16 × 64 × 8 = 8,192 joins. A batch that ends with unchanged increments
can thus impose work on every later edit.

## Display redraws

Begin with 16 empty lines and a miss at display row 17. In each of eight
batches replace each of the two endpoint lines with 16 successive long
versions followed by a short label. Each long version contains 1,024 tabs
and four digits. Requests for 15, 17, 1 and 16 follow the batch. Both
endpoint rows are measured before the next batch, including after a
switch to blocks.

The raw length of 1,028 bytes gives a lower bound of 17 fragments.
The tab allowance exceeds 17 × 64 bytes, so the height check expands
the text. The block path also expands tabbed edits to measured rows.
This produces 256 × 4,100 = 1,049,600 expanded bytes across versions
that never appear in a reply. This counts cumulative expansion work.
Only a fraction of those bytes have to be live at once.

## Coalesce writes at each query

The test implements a small streaming filter in `last_writes`. Keep
the most recent complete row per edited index. At a query, forward these
replacements, clear the pending dictionary and forward the query. A
trailing batch has no observable result. The harness materializes the
filtered tuple to preserve the input format.

For each index, the original and filtered streams leave the same final
row at the next query. Writes to distinct fixed positions commute. By
induction the two snapshots match at every query, including visible
fields that leave the score unchanged. The inventory example drops from
1,216 replacements to 38. All 38 preserve the increment, so the guide
needs no repairs or tree joins. The display example drops from 272 to
16 replacements, all short enough to avoid tab expansion.

This also applies to a route planner receiving revised travel times
for fixed road segments between route requests. It requires complete,
side-effect-free replacements with no intermediate observers. Relative
changes, insertions that renumber positions and per-write notifications
need different handling. Input generation and delivery still cost work.
The filter reads every event and holds one row per distinct pending
index. If each change targets a different position, dictionary updates
can add overhead without saving a single applied write.

## Verification

Run `python3 -B audit.py trial.py improved.py` with the two trusted source
locations. A separate reference reconstructs display fragments using
tab-stop arithmetic and builds fresh numeric scores at each request.
It compares complete ordered replies and nested types with direct and
translated searches. The reference and translated search also run on
the filtered streams. Selected answers are rechecked after later calls.

The checks include all three-row ledgers over increments −2, 0 and 2
and three-row fleets over spare capacities 0, 1 and 3, each with all
pairs of replacements from the same sets. They cover 512 triples of
text lines, partial prefixes, negative balances, equal scores, large
integers, empty sequences and edits around power-of-two block boundaries.
All comparisons agreed on these finite cases. The work counts above
follow from the constructed inputs and control flow. They exclude other
index work, allocation and reply construction and give no timing estimate.
