# Reuse a finished value by its output position

A workshop packs parts in trays of twelve. The first step rounds the part
count up to a tray count. The second formats a ticket with the number of
trays and available slots. Orders for 13 and 24 parts both need two trays,
so both receive `T02 (24 slots)`. The original orders can all be distinct.

## One lookup per prepared key

The mapper prepares every item in order. For an eligible intermediate it
uses a dictionary's `setdefault` with the current output position. A new
key returns that position and the mapper calls the finishing function
immediately. An existing key returns an earlier position whose answer is
already complete. Only internal integers take part in this test. The
answer itself can be false, unhashable or opaque.

Exact integers, strings and bytes have separate dictionaries. This keeps
text and binary data apart even when their hashes match. The dictionary
checks equality within each type to resolve collisions. Booleans,
subclasses and other objects always reach the finishing function directly.

## Bounding storage and work

The index admits integers up to 8,192 bits, strings up to 256 code points
and byte strings up to 1,024 bytes. Larger keys go straight to the
finishing function. Between windows of 64 positions, the mapper checks
the combined entry count. It clears all three dictionaries above 1,024
entries, or above 128 if the window had no hits. Each window can add at
most 64 keys, so at most 1,088 entries are live. Clearing the dictionaries
leaves completed answers in place. The output list grows with the batch
and becomes a tuple on return. No lookup survives the call.

Fewer than twelve items use a direct map. A window without hits also
triggers direct mapping for the next 64 items. Each further window without
hits doubles that span up to 512. A hit resets the span. Direct mapping
checks the resulting length because a callback raising StopIteration
can silently shorten a map. The mapper reports RuntimeError in that case.
Other exceptions, including a callback's KeyError, propagate immediately.

The thresholds are heuristics. A direct span can miss a burst of repeats,
and a reset can discard useful keys. Repeated raw inputs still incur the
preparation cost. For a cheap finishing step, type checks and indexing can
cost more than recomputing the answer.
