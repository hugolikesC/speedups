# Reuse repeated items and scores independently

The first frame can contain many distinct items that collapse to a few
scores. For example, 128 different integer keys scored by remainder modulo
four require 128 scores. The first 96 scores contain four distinct values,
so the post table needs just four calls. If instead the items themselves
repeat, a hit in the item table returns the final answer in one lookup.
Both tables start empty in each job and are allocated only on demand.

## Decisions during the job

For at least 32 inputs, inspect up to 96 leading keys. Use a table when
at most three quarters of that sample are distinct or at least six of the
first twelve keys are cached. Substantial overlap with the last directly
computed column can also trigger promotion. For plain items and for raw
scores, this can seed a table by pairing the old column with its results.
The watch path needs fresh dependency records before caching items.

Without item reuse, compute the score tuple directly. An equal raw tuple
preserves the previous answer. Otherwise the same decision rule applies
to these scores, even if the items were all new. Both tables survive a
switch to direct calculation. The samples only select how to compute the
answer. Every lookup uses the complete integer key.

## Changes and ordering

On a watched item miss, record the item under each field read. A changed
field removes those items before the next calculation. If every field
previously read is unchanged, determinism preserves each branch and read.
Recomputation registers any new reads. Old registrations under other
fields can cause extra misses. With one field, a change clears the item
table. Direct watched results are never copied into that table. The post
table depends only on the score.

An identical request can replay its answer if fields did not change or
the last request used the item table and no reader was invalidated.
Equal final columns also permit reusing the ranking. For one winner, use
the first maximum. If every position ties, the first k positions win.
For small k, a count can prove that the maximum fills the entire result.
Successive searches then resume after the last winner, scanning at most
one column in total. Otherwise a stable descending sort preserves the
ascending position order of tied scores.

## Costs and limits

With ordinary hashing and bounded integer costs, mapping takes expected
linear work in positions, edits and recorded reads, plus callback work.
An old column can be copied once per transition to a table. Each reader
registration can be removed once. Ranking costs linear work for the
shortcuts or O(n log n) for sorting n positions. Besides answers and
fields, space covers a few columns, cached distinct items and scores,
and the recorded field and item pairs accumulated during this job.

A repeated prefix followed by unique keys can pay for a table with few
hits. A changing field read by every key can invalidate the whole table.
When just k minus one positions tie for first, the maximum and count
passes still lead to a sort. Cheap callbacks, large integers and frequent
changes in distribution can make direct evaluation preferable.
