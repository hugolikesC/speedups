# Check snapshot state and repeated work

Run from this repository's root with Python 3.10+.

```sh
python3 -B benchmarks/record-output/verification/check.py
```

The [checks](check.py) generate their own inputs. They use the public
[SnapshotEncoder contract](../../../docs/snapshots.md) and inspect private
fields of [this implementation](../../../speedups/snapshots.py). Review
the field and operation checks if the representation changes.

## One edit order triggered 95 encodings of one answer

Start with 144 sorted names carrying distinct versions. Change the first
96 names. One now uses a new version A and the other 95 share a new
version B containing a 4,096-character string. Move A from the first
position to the second, preserving which names change and how often
each version occurs. The table counts calls to the payload encoder
during the update. Both versions returned correct output bytes.

| Package | A first, calls for A and B | A second, calls for A and B |
|---|---:|---:|
| Revision `19b5cbe` | 1 and 95 | 1 and 1 |
| 0.12.1 | 1 and 1 | 1 and 1 |

In the original code, different first and last versions with an unseen
first version could bypass the local index. The revised update remembers
each freshly encoded version even on that path. The check requires
one encoding per fresh ID for all 96 positions of A. The operation count
applies to this particular patch. Elapsed time and the cost of other
encoding paths can differ.

To print just the two pairs for a separate trusted checkout, set `old`
to that checkout's root. The command imports its package without writing
to it, downloading history or modifying the active checkout.

```sh
python3 -B benchmarks/record-output/verification/check.py --pair "$old"
```

## What else is checked

- A 512-row document contracts to one row, then grows and shrinks again
  before clearing. The checks cover saved fragments and direct output.
- A sliding window of nine names advances 3,000 times. It reuses mutable
  containers after retiring their IDs. Only a new value needs encoding
  on each shift. A selection of earlier replies must survive unchanged.
- Across 300 cycles a moving alias keeps its payload. Subsequent in-place
  changes receive fresh IDs, including Boolean versus integer changes and
  dictionary member order. Sixteen large IDs have equal integer hashes.
  Five rotate among stable names.
- Each of 13 sorted row positions gets a missing version and an unsupported
  value during cold encoding, a patch, a move and a full replacement.
  After all 104 failures the encoder must have empty state and allow
  version numbers to start over.

The tests compare complete bytes with independent full serialization
and check the retained names, ordered versions, lookup positions, row
prefixes, payload strings and final bytes. A separate `tracemalloc` pass
reports live Python allocations after each contraction stage and the
peak during the sequence. Inputs and expected bytes already exist before
tracing. The pass skips tracing if it is active already.

One CPython 3.13.18 run reported `4,272,261 → 689 → 2,117,443 → 629 → 320`
live bytes across those five stages, with a 6,377,428-byte peak. Counts
include some test bookkeeping and exclude memory outside Python's tracer.
There is no byte or timing threshold. The suite passed on CPython
3.10.22, 3.13.18 and 3.15.3.

## Timing two complete replies

Both inputs are supplied in advance. The [timing plan](PLAN.md) counts
setup, a complete first document, one edited document and release of the
instance. The [results](RESULTS.txt) include the independent simple memo
and direct encoders. For the A-first case the median paired old/fixed
ratio was 6.252 on CPython 3.13.18 and 3.556 on 3.15.3. The A-second ratios
were 1.000 and 0.997. Sharing a payload with a simple dictionary was
similarly fast on these two-reply cases.

The cost of the extra lookup table is visible when 96 distinct incoming
IDs have identical integer hashes. The old/fixed ratio fell to 0.732 and
0.709. A direct full encode also won all four cases with small values.
Do not infer the size of a timing gain from the number of calls avoided.

From this directory, verify and regenerate the table without new clocks.

~~~sh
python3 -B trial.py --report py313.json py315.json
~~~
