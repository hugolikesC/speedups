# First-batch mapping with exact block reuse

A stream of distinct identifiers can turn into a repeating sequence midway through a batch. This map considers each block of up to 2,048 positions separately. It requires a pure function whose immutable result depends only on the input value.

Short tuples go directly through a list comprehension. For larger tuples, reuse requires every element to have the same exact built-in type, either int, str or bytes. The type check uses identity and never compares input values. Any other input goes through the ordinary path with one call per position. Callback exceptions propagate, with StopIteration converted to RuntimeError so it cannot silently truncate the output.

## Recognizing repetition

A uniform tuple needs one result. If a block equals the preceding block or its matching prefix, the corresponding results are already available. Otherwise, the next occurrence of the first key suggests a period. The algorithm verifies equality across the entire overlap before repeating the mapped prefix and copying any partial final cycle. A short matching prefix alone cannot authorize reuse.

When the first key has no early recurrence and both ends look diverse, the algorithm can map the block directly. This decision applies only to that block. For other blocks it tries the previous dictionary, then builds a new one in first-occurrence order if needed. Missing keys trigger calls in that order. Dictionary membership preserves legitimate results such as None and False.

The period check works on complete values, including integers that share low bits. Dictionary lookup also checks equality on hash collisions. Structured keys can still make hashing expensive.

## Costs and limits

The lookup holds at most two dictionaries of 2,048 keys during replacement. The diversity sample uses keys from the current block. Extra slices and mapped pieces are bounded by the block size. The output list and the final tuple each need space proportional to the batch length. No lookup survives the call.

Exact cycles and recurring groups can avoid many callbacks. A diverse sample can hide a repetitive middle, and the first recurrence can miss a longer period. Keys evicted at a block change can require another evaluation. The type scan, comparisons and temporary storage can outweigh any savings on cheap functions or changing inputs.
