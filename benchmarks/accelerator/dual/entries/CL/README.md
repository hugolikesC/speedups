# Selective reuse in a two-stage map

Suppose a print shop receives records such as `map 13` and `sign 13`. The first stage reads the quantity. The second calculates how many sheets of twelve labels are needed. Both records need two sheets. On a long order list, sharing that second calculation can help even if every record is different.

## Choosing the loop

A short request goes directly through two nested maps. Larger jobs begin with a window of required work, roughly the square root of the batch length and capped at 128 items. A hit on the original input skips both calls. A hit on the prepared value skips just the second.

When at least two hits cover at least one position in sixteen, the next window grows. Each stage contributing at least one hit per 32 positions keeps its lookup. If only the second stage qualifies, a lazy map feeds it prepared values directly.

After a weak window, nested maps handle a stretch of at least eight initial windows or a third of the job, whichever is greater, limited by the remaining input. A full window left after the stretch gives both stages another chance. Otherwise the maps finish the job. No position is processed twice to choose a route.

## Safety and limits

Each stage chooses its first eligible exact type from int, str and bytes. That table only receives keys of the chosen type. All other types bypass it, including bool and subclasses. The dictionary stores indices into the answer list, so even an opaque or false-valued result needs no test. Each stage clears its table before inserting a 4097th key. The tables exist only during this call.

The loop finishes each position before advancing the input iterator. Explicit calls translate StopIteration to RuntimeError. A map can silently truncate on that exception, so every mapped stretch checks the exact output count before another stretch starts. Other errors, including callback KeyError, propagate unchanged.

The probes cost extra on distinct values and cheap functions. Repeats outside sampled windows can go unnoticed. A change of dominant type or a table flush can also limit reuse. The method needs linear output space plus two bounded dictionaries.
