# Sharing the second stage of a first batch

An inventory export includes stock tags such as `ink,I54`, `clay,C42` and `ink,I55`. Extracting the material leaves two distinct words. On a long list, the first and third rows can share the formatting of `Ink shelf` even though their stock IDs differ.

The program calls the first stage once per item and resolves its final answer before requesting the next item. It keeps no index of the original rows. Up to 32 items go straight through two built-in maps. This path has no table or per-item type checks.

## Deciding when to keep looking up results

Longer batches start with a window of actual work. Its length is the integer part of the square root of the batch size, capped at 256. A hit earns a second window. Subsequent windows double up to 4,096 items while at least one in sixteen positions reuses a result.

When reuse is scarce, the program switches to direct mapping. For batches of at least 256 items, a switch before halfway leaves one more chance to detect repetition at the midpoint. With all distinct intermediate values, at most two windows use the dictionary. Dropping the checks elsewhere can miss repeats, especially when similar rows arrive far apart. The thresholds are heuristics.

## Correctness and limits

One dictionary stores up to 4,096 intermediate keys per call. Only the first eligible exact type observed during lookup can enter it. This keeps integers, text and bytes separate. All other types go directly to the second stage, without comparisons or hashing. A private missing marker lets any immutable result, including `None` or `False`, be a hit.

A shortened map signals a callback raising `StopIteration`. Length checks catch that failure before another segment can start. For explicit calls, Python converts the exception to `RuntimeError` as it leaves the segment generator. Other errors propagate.

The output tuple consumes successive segments, each buffering at most 4,096 results. A final direct stretch streams into the tuple without another buffer. Cheap formatting may leave too little work to offset lookups. Repeating the original rows still incurs the cost of preparation.
