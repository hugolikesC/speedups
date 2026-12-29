# Sharing a second stage on the first batch

A print queue contains distinct records such as `print-7|sky_blue` and `print-21|sky_blue`. The first function extracts the pigment code. The second turns it into a display name such as `Sky Blue`. Both records require parsing, but the formatted name can be shared even when no record repeats.

## Index the output by intermediate value

The loop prepares each item once. During indexed stretches it uses a separate dictionary for each exact built-in type among integers, text and bytes. It remembers the active dictionary so consecutive values of one type need just a type identity check. All other intermediate types go directly to the second function. The original input has no separate index.

Each dictionary maps a prepared value to its first output position since the last reset. A single `setdefault` either inserts the current position or returns an earlier one. For an insertion, the loop computes and appends the result immediately. For a hit, the earlier position already holds the answer. This works for unhashable results, false values and `None` without testing the result itself. Dictionary equality resolves hash collisions.

## Limit work on new keys

Jobs shorter than 16 positions use nested maps. Larger jobs start with 32 indexed positions. When at least one in 32 positions reuses an answer, the next indexed stretch doubles up to 256 positions. With fewer hits, nested maps handle the next 128 positions directly. Further cold stretches double the direct interval up to 512. Every stretch computes part of the requested answer. There is no separate training pass.

The loop reserves space before each indexed stretch and clears the dictionaries together if they could exceed 4,096 total keys. Cold stretches also discard the tables after the running count of indexed misses reaches 256. The count includes ineligible values, making it a conservative bound. The direct path temporarily slices at most 512 input references. All index state expires on return.

Direct intervals and resets can miss repeats. Cheap formatting, frequent type changes, costly hashes and many unequal keys with the same hash can outweigh the benefit. Both paths resolve the current result before preparing another item. A callback raising `StopIteration` causes a runtime error, detected by a short result on the map path. Other exceptions propagate.
