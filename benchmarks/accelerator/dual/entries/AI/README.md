# Looking for reuse at two stages

A tile list contains entries such as `lime/14` and `ink/14`. Preparation
extracts the tile count. Finishing divides by six and rounds up to find the
number of trays. Both entries need three trays. A repeated label can skip
both calls. A new label with the same count can still skip the second call.

## Choosing where to look

Jobs shorter than 24 positions use nested maps directly. Longer jobs start
by trying both dictionaries on 16 positions. These calls produce the real
answers in order. With no hits, the next 32 positions go through nested
maps. Each unsuccessful window doubles that gap up to 512. At that limit
only 16 of every 528 positions use dictionary checks during a run of misses.
The dictionaries survive the gaps, so an earlier value can still match.

A hit enables its stage for the next block of up to 128 positions. An
input hit saves two calls, so the rule keeps that dictionary active at a
hit rate of one in eight. A prepared hit saves one call and needs one in
four of the remaining positions. These thresholds assume roughly similar
callback costs. When only one dictionary is active, eligible positions
minus dictionary growth gives its hit count. Both stages get another
short trial when neither qualifies or after 1024 active positions.

## Correctness and limits

Purity makes the final answer a function of either the input or the
prepared value. Each dictionary stores answers for one exact key type,
chosen from int, str and bytes. A type check precedes each lookup or
insertion. Other types bypass that table. A trial that gets no hits at a
stage can switch its key type after clearing the table. This keeps text
and bytes separate and excludes booleans and subclasses. Membership
checks leave answers such as None and False unambiguous.

Every miss resolves the current answer before the next preparation.
StopIteration becomes RuntimeError, detected by a short output when map
consumes the exception. Other callback errors propagate directly.

Before a block could push either table above 4096 keys, that table clears.
The job also needs output storage and bounded tuple slices. A gap can
hide a burst of repeated values. Changing types, a large working set or
cheap callbacks can make the type checks, hashing and table setup cost
more than recomputation.
