# Switching between direct calls and shared answers

`candidate.run(fn, items, key=None)` returns a list in input order and
the exact number of evaluations. Supply a finite list, a deterministic
function with safely shareable results and stable dictionary keys. A pure,
total projection can supply keys for unhashable rows. Equal keys must
guarantee interchangeable answers.

The first timed calls contribute real answers. Tiny batches run directly.
For cheap work the policy can finish directly, compare two direct loops
on long inputs, or verify a short period by checking object identity at
every position one lag apart. A repeated pattern starts at the current
output offset, even when the prefix ends partway through a period.

Otherwise a local dictionary starts with completed results. Lookups run in
blocks. Sparse or slow blocks can give way to direct spans. Rising callback
cost or new repetitions can bring reuse back. Two sampled keys help detect
expensive hashing and collisions. Timing and hash agreement alone never
authorize sharing. Each lookup miss calls the function on the current
original item. The count adds direct calls and dictionary growth during
lookups, excluding entries copied from earlier answers.

The lookup loops build on the public universal methods E and F. The
identity check adapts F's lag idea. Map lengths are checked to catch a
callback raising `StopIteration`. No table survives a batch.

## Check

Run `python3 -B check.py` here with CPython 3.10 or newer. Append the path
to `benchmarks/universal/S/check.py` to run its public audit too. The local
tests include collisions, numeric aliases, distinct NaNs, callback failures,
late pattern breaks and controlled clock tests for changes of schedule.

In exploratory CPython 3.15.3 runs on the 27 public generated cases, the
geometric mean of the fastest of four fixed median times divided by this
method's median was 1.008 on each public seed, rounded to three decimals.
E scored 0.997 and 0.998, F 0.989 and 0.994. These are training results.
The gaps are small enough to vary with load. A misleading prefix can
commit a cheap loop too early, and late collisions can escape the sample.
The dictionary can grow to one entry per distinct key.
