# A map that adapts within one batch

Call `run(function, items)` with a tuple and a deterministic function whose
results are immutable. Each call starts empty. The result is a tuple in
the original order, including duplicates.

Short inputs go straight through map. Before comparing or hashing keys on
any other input, the processor checks the exact type of every element.
Only a uniform tuple of plain integers, strings or bytes permits reuse.
A mixed tuple, subclass or unsupported type takes the direct path with one
call per position. Each callback map checks its output length so a callback
raising StopIteration becomes a RuntimeError. Other exceptions propagate.

## Changing traffic

Blocks grow while the same strategy keeps working. A change of strategy
resets the width. A block starting with long text has a smaller upper
limit and tests two values for repetition by equality. Other blocks sample
keys near the beginning, middle and end. These probes only decide whether
to examine the distinct keys more closely.

If a quarter or more of the calls in the remaining block can be avoided,
the processor evaluates missing keys in first-occurrence order. A dictionary
lookup restores the whole block, including results such as None and False.
The next block can use the dictionary immediately. On a miss, the prefix
already gathered stays in the output and the remaining suffix gets its
own decision. Only the dictionary lookup catches KeyError.

An admitted block's distinct count suggests a possible cycle length.
Rounding the next width to a multiple can align repeated sequences. Copying
a preceding output slice always requires full equality of the corresponding
input slices. Wrong guesses never authorize reuse.

## Costs and limits

The retained dictionary holds at most 3072 keys. Before an insertion would
exceed the limit, it keeps only hits needed in the current block. Temporary
blocks contain at most 1024 positions. The output list and returned tuple
take linear space. With ordinary hash costs the work outside callbacks is
linear in positions plus the cost of comparing and hashing variable-length
values.

Simple conversions can be cheaper than the type pass and probes. Sparse
repeats can escape a sample, a new region can start inside a large block,
and long strings sharing a prefix can make equality costly. A working set
larger than the dictionary may force repeated evaluation.

Run `python3 -B -bb check.py` for differential checks, changing traffic,
hostile key types and callback errors.
