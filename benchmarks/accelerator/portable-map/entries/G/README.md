# A small first-batch map with bounded reuse

Call `run(function, items)` with a tuple and a deterministic, side-effect-free function returning immutable results. For plain strings, integers or bytes, equal inputs of the same type must give interchangeable results.

Empty, single and two-item requests take direct paths. Through five items the function skips type scans and dictionaries entirely. For longer requests it checks exact type identity across the whole tuple before using any values as keys. A mixed tuple or an unsupported type gets one call per position in order, even if only the last value rules out reuse.

From six items onward, a request repeating one eligible value needs one callback and a tuple repetition, even across block boundaries. Other eligible requests are split into blocks of at most 4096 items. Each block starts fresh so an earlier stream of unique values cannot disable later reuse.

- A constant block needs one call.
- In longer blocks the first recurrence of the initial value suggests a possible period of up to 64 items. Equality of the two overlapping slices verifies the shift at every position. This proves that each later value equals its counterpart in the first period, including a partial final copy.
- A local dictionary visits distinct values in first-occurrence order. The all-distinct case evaluates its sequence directly. Otherwise the function fills the dictionary and reads the results back in input order. A verified period needs only its first copy evaluated before replay.

The code invokes the callback directly so a raised `StopIteration` becomes a chained `RuntimeError`. Other callback errors propagate unchanged. No imports, tables or reusable state are needed at module load.

The shortcuts suit repeated labels, constant spans and short cycles. Small repeats can be missed. Irregular patterns, long cycles and repeats that cross block boundaries can require extra work. With cheap callbacks or mostly unique inputs the type check, hashing and slice comparisons may outweigh any savings. The live lookup holds at most 4096 keys. Verification slices and replay buffers are block-sized. Assembling the output can temporarily hold both a list and a tuple of result references.

Run `python3 -B -bb check.py` for deterministic checks of values, invocation order, changing traffic, hostile inputs, exception handling and independence between calls.
