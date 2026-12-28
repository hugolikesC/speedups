# Replaying batches across interruptions

A single frame takes a short path without history or read tracking. For
multiple frames, the most recent reply is immediately available when the
items compare equal and the replacements preserve every field used by that
reply. This also works for jobs with no fields.

To find an older reply after a burst of other work, the loop looks up the
length and the first, middle and last item. It checks the full item tuple
and all recorded field values before reusing that reply. It looks up the
candidate before saving the outgoing frame, so two alternating frames can
even have the same lookup key. More collisions can evict useful entries.

## Why the field check works

The reader records a field's value on first access. All replacements take
effect before a batch. An unchanged sequence of earlier reads forces the
same next read and branch because the score is deterministic. The
intermediate value and its pure transformation must therefore agree. A
change to a routing field invalidates the active item map even when the new
route produces the same result. A saved batch can become usable again if
its recorded values return.

## Deciding when to build an item map

For at least 16 items the loop checks up to 32 leading positions. If at
least a quarter are duplicates, it computes each distinct item on demand
and stores its final value. If half the sampled distinct items recur from
the previous calculation, it can also seed a map from the earlier items
and their already computed values. The previous input must fit within
twice the current length and a continuing map within four times that
length. These are cost heuristics. Every lookup uses the full integer key.

An overlapping batch extends the same record of reads only while those
fields still agree. Extra reads can cause a conservative miss for an
older batch. Equal complete value tuples allow the same ranking. Otherwise
the first maximum wins for one place, and stable descending sorting of
positions handles larger selections.

## Costs and limits

For n positions, item comparison, map construction and output assembly
each cost at most linear work under ordinary hashing and fixed integer
costs. Add the callbacks on misses. A fresh sort can cost O(n log n).
An immediate repeat checks at most the current edits after item equality.
An older hit can require checking the entire shared record of reads.

Each job keeps its replies, references to earlier batches, one archive
entry per distinct lookup key, the live field dictionary and retained
records of reads. Those records can each grow to the field count. Only
the current item map and last computed value tuple are needed for seeding.
Nothing is shared across jobs.

A repeated prefix followed by an unrelated tail can trigger a wasteful
map. Frequent changes to one shared field can require repeated rebuilds.
For cheap callbacks on unique items, even the sample and field bookkeeping
can cost more than a direct loop.
