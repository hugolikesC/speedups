# Reuse the finish step on a first batch

A packing list has different order numbers but repeated quantities. The first step extracts the quantity. The second calculates cartons of four units. Quantities 9, 5, 9, 0 and 4 need 3, 2, 3, 0 and 1 cartons. The second occurrence of 9 can reuse the first result even though the orders differ.

## What the lookup stores

Every input goes through preparation. Three dictionaries map exact integer, text and byte intermediates to earlier output positions. Separate dictionaries avoid comparisons between bytes and text. The lookup only tests its own position for a miss. Position zero is valid, and any final value can be reused, including False, None and unhashable objects. Booleans, subclasses and all other intermediate types go directly to the finish callback.

The dictionaries admit at most 4096 distinct keys in total and then keep those keys until the call ends. Only the output list and returned tuple grow with batch length. The implementation never hashes a raw input or a final result to decide reuse.

## Limiting the cost of misses

Batches shorter than 16 use nested maps. On larger batches, each hit resets a count of consecutive misses. The limit is twice the integer part of the square root of the batch length, capped at 256. This gives an initial group of keys many possible matching pairs while limiting the work spent looking for repeats.

At the limit, ordinary maps process the remaining inputs. If the midpoint is still at least four such limits away, the maps stop there and lookup gets one more chance using the same dictionaries. When every intermediate is distinct, at most twice the limit in positions incur a lookup. A change to repeated values can fall entirely inside a skipped region. Rare hits can also keep dictionaries active for a job where the finish step is cheaper than lookup.

## Ordering and errors

A lazy map supplies one intermediate at a time. The finish result is resolved before the next input is prepared, including during direct processing. A callback KeyError propagates normally. An explicit finish call that raises StopIteration becomes a RuntimeError. A map can silently stop on that exception, so every direct segment and the complete job must produce exactly the expected number of answers before work can continue or return.
