# Mapping a batch that changes from unique to repeated values

`run(function, items)` returns a tuple in input order. The callback must be pure, give interchangeable results for equal values of the same supported type and return immutable values. All work and storage belong to one call.

Short batches go straight to `map`. Before comparing or hashing any item, the reuse path checks the entire tuple for one exact type among `int`, `str` and `bytes`. A single exception to that rule, even at the end, sends the whole input through direct evaluation in order.

## How a region is handled

An eligible constant tuple needs one callback result. Otherwise the code works in blocks of up to 1,024 positions. An exact repeat of the previous block or its prefix copies earlier answers. A block beginning with known keys can use dictionary lookups until the first miss. Only the remaining suffix needs a decision.

A small sample of the edges and interior looks for repeats or overlap with saved keys. A seemingly fresh region goes through ordinary mapping. Otherwise an insertion-ordered dictionary collects distinct keys. Two iterators over the same ordered sequence pair each missing key with its callback result in one table update. Expansion looks up every position. Dictionary equality resolves hash collisions. Neither a sample nor a matching hash establishes equality.

Python's `map` can stop early if a callback raises `StopIteration`. Each callback path checks the resulting length or table growth and raises `RuntimeError` on truncation. Other callback errors propagate.

## Costs and limits

The reusable table holds at most 4,096 keys. A group that would exceed capacity starts a new table. Temporary groups are block-sized, and result storage is linear in the number of positions. Local decisions allow repeated values late in a batch to benefit independently of an earlier unique region. Samples can miss repetitions, and resets can cause recomputation. The type pass, slices and hashing can outweigh the work saved on cheap callbacks.

Run `python3 -B -bb check.py` on Python 3.10 or later to check ordered results, type safety, changing traffic and error propagation.
