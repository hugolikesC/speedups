# Carrying mapped values between neighboring blocks

`run(function, items)` maps a pure function to an immutable tuple in order. Short inputs go straight to `map`. Before any value comparison or hashing, the reuse path checks that every input has the same exact built-in type, one of `int`, `str` or `bytes`. All other inputs use direct evaluation, including a tuple whose only different type occurs at the very end. A length check detects a callback raising `StopIteration` and reports `RuntimeError` instead of returning an incomplete tuple.

A uniform tuple needs one evaluation. Otherwise the algorithm considers 512 items at a time. Equal adjacent blocks reuse the previous result tuple. For a changed block, up to 48 keys from its beginning, middle and end suggest whether to share work. Repetitions, overlap with the previous sample or hits in the current table can each justify reuse.

The first repetitive block can borrow the previous block's results even if that block used direct evaluation. The algorithm pairs those keys with their existing answers. It evaluates missing keys in first occurrence order and gathers results by exact dictionary lookup. Samples never establish equality. A block that appears unrelated goes back to direct mapping and releases the table.

Before a fill would exceed 4096 keys, only hits needed by the current block survive. Everything is local to one call. Beyond the output, storage consists of the bounded table and a few blocks of temporary references. With ordinary hashing, lookup and assembly take linear work plus the cost of callbacks and value comparisons.

Repeated patterns arriving after a unique prefix can benefit. Very cheap callbacks may cost less than the type scan and sampling. Repetition hidden between samples can go unnoticed, and a few shared keys can encourage a table for an otherwise unique block. Long gaps can also lead to evaluating an old key again.

Run `python3 -B -bb check.py` for exact values, call order, block transitions, table rollover and error handling.
