# Reuse earlier output positions in a two-stage map

A print shop labels paper samples by finish. Preparing the distinct codes `SAT-31` and `sat-42` produces the same lowercase byte string `sat`. Once the first label is available, the second position can reuse the word Satin. A repeat of the entire sample code can also skip preparation.

## Choosing the lookups

A small sample of the input covers the first eight positions and up to sixteen spaced positions. If the first item is a plain integer, string or byte string, the sample checks only that exact type for duplicates. A repeat enables an input dictionary for that type. The sample calls neither stage. It can miss later repeats or enable a dictionary that gets little use.

The second lookup works independently, including on batches of entirely distinct inputs. Each eligible intermediate type gets its own dictionary on demand. The loop keeps the most recent dictionary handy when successive results have the same type. Separate tables prevent comparisons between text and bytes. A boolean, a subclass or any other unsupported object passes directly through the corresponding stage.

## Why a position works

The dictionaries store positions in the output list. For an intermediate key, `setdefault` finds an earlier position or inserts the current one in a single operation. Every earlier position already has a complete result because the loop finishes each item before preparing the next. A new position triggers the callback, and an exception ends the call. Lookup never examines an output value, so false values, missing labels represented by `None` and unhashable results all work. Callback errors propagate, with `StopIteration` converted to `RuntimeError`.

Both stages have separate limits of 4096 keys. On a miss at capacity the input dictionary clears, while the intermediate lookup clears its largest type partition. That frees at least a third of its slots and can preserve recurring keys of other types. A cycle just over capacity in one type can evict useful results repeatedly. Cheap callbacks, many type changes and unique intermediates can also leave the bookkeeping cost unrecovered. All dictionaries belong to one call.
