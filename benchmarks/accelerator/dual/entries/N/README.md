# Independent reuse decisions for two ordered stages

A folder list might contain `01/north-pier` and `03/north-pier`.
A first step extracts the tag after the slash. A second step turns
`north-pier` into `North Pier`. Both folders need a result. They can share
the second step even though their full names differ.

`run(prepare, finish, items)` expects pure, deterministic stages and
immutable values. It returns a tuple in input order. A source hit resolves
both stages. Otherwise the processor calls `prepare` and looks for a result
under the intermediate value when that lookup is active. Each current
answer is resolved before the next input reaches either callback.

## Detecting later repeats

Jobs shorter than 16 items go directly through nested maps. Longer jobs
start with a block of 24 positions. Block length doubles up to 97, an odd
limit that varies the alignment with even periods. A long final block
reserves its last 24 positions for a fresh decision.

Each stage gets eight actual visits per block to find a hit. A hit keeps
that lookup active until the block ends. A source hit skips the second
stage entirely and spends none of its visits. When both lookups have
stopped, nested maps handle the rest of the block. The next block tries
both again. This can pick up a change from unique to repeated tags late
in a job. There are no extra callback calls for testing reuse.

## Correctness and costs

Each stage has separate dictionaries for exact integers, strings and
bytes. A run of one type keeps its dictionary selected. Type changes
select a new dictionary by type identity. Other values bypass lookup at
that stage, including booleans, subclasses and unhashable objects.
Dictionary equality resolves collisions within a type. Text and bytes
never compete in one dictionary.

The dictionaries store output positions. This lets any result, including
`None` or an object with no safe comparison, pass through unchanged.
A callback error propagates. Direct maps check their result length because
a callback raising `StopIteration` can truncate iteration. Both paths
report that error as `RuntimeError`.

Each stage clears its own dictionaries when even one new entry per
remaining position in the block could exceed 4,096 keys. The job also
stores its output and temporary block data. Sampling can miss brief
clusters or keep a lookup active after a single chance match. Clearing
can discard useful entries, and cheap callbacks may cost less than the
extra checks.

Run `python3 -B -S -bb check.py` for independent ordered evaluation, mixed
types, late repetition, cache turnover and error checks.
