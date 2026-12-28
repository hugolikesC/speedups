# Bounded reuse after a distinct prefix

The input is one tuple and a pure function of the value of each item. Short requests go straight to map. Before comparing or hashing any input, longer requests must pass a scan for a single exact type, either int, str or bytes. One different type anywhere sends the entire request to direct evaluation. This also excludes subclasses and mixed integers and booleans.

## Detecting repetition

The loop considers blocks of up to 2048 positions. It samples every 32nd position before the last 32 positions and includes those last positions in full. In a periodic stretch covering a whole block, short periods repeat inside the tail. For longer periods the complete tail covers every offset modulo the stride, so a copy one period earlier can meet a sampled position. Arbitrary repeated pairs can still fall between samples.

While the samples show no repeats the loop postpones evaluation. If this continues through the end, one direct map builds the result without a distinct-key dictionary or an intermediate output list. Otherwise the loop evaluates the postponed prefix in order before processing the first repetitive block.

## Reusing results

A dictionary collects block keys in first occurrence order. Each key takes its previous value if available, or calls the function once. Positional lookups restore the original order and multiplicity. A uniform block can repeat a single result. For later blocks the loop first tries gathering the whole block from the saved dictionary. If any key is missing, the failed gather has made no callback. A sample that repeats internally or overlaps the dictionary selects a rebuild. Other blocks use direct evaluation.

Only actual dictionary membership authorizes reuse. This handles hash collisions and results such as None and False. Any direct map shortened by StopIteration raises RuntimeError before another block starts. The dictionary loop translates that exception explicitly.

## Costs and limits

The old and replacement dictionaries together cover at most 4096 distinct keys. They are local to one call. Temporary samples and slices are bounded by block size. The output and its assembly take linear space. Under ordinary hashing the selection and gathering work is linear in input length, excluding callback costs.

Expensive calls on repeated values can justify the extra passes. On distinct keys the type scan and samples add overhead. A single sampled repeat can trigger a table for an almost distinct block. Rare duplicates, long periods and replacements of the saved dictionary can all lead to repeated calculation.
