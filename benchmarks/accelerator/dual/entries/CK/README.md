# Reusing work between two ordered callbacks

Suppose orders ship in cases of twelve. The first callback rounds a unit
count up to a case count. The second prepares the shipping label. Orders
for 13 and 24 units can share the label for two cases. Another order for
13 units can also skip the first calculation.

## Choosing where to look

Very short jobs use nested maps. A constant batch of eligible inputs
can repeat one answer after a type and equality check on every item.
Otherwise the first eight positions build two dictionaries during the
requested work. Each dictionary maps a key to a position in the growing
output list. An input hit skips both callbacks. A hit after preparation
skips just the second callback.

When reuse avoids at least one finish in eight, the next block grows by
a factor of four up to 512 items. If only prepared values repeated, the
loop uses map for preparation and skips the input dictionary. It checks
both stages again after a full 512-item block on that path.

With less reuse the mapper checks the next input before switching. A
known key starts another block with both dictionaries. Otherwise it runs
a direct stretch, then checks another eight positions. Direct stretches
grow from 31 to 511 items.
The dictionaries survive these stretches so later checks can find older
keys. The thresholds are heuristics. Brief bursts can fall between checks,
and the cost of either callback is unknown. Dictionary work can dominate
simple arithmetic. A missed repeat can matter more for a costly formatter.

## Semantics and storage

Each dictionary accepts one exact type at a time from int, str and bytes.
A different eligible type clears that dictionary before lookup. Other
objects pass through their stage without key operations. Positions allow
any immutable reply, including None or an unhashable object. Each table
clears before adding a new key beyond 4096. Storage also includes bounded
tuple slices and the output list and tuple. No table survives the call.

Nested maps resolve each finish before the next prepare. If a callback
raises StopIteration inside map, a short output ends processing immediately
and becomes RuntimeError. Direct callback calls translate that exception
too. Other exceptions propagate, including KeyError from either callback.
