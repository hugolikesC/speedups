# Does the position of a shared edit matter?

This is a targeted timing companion to the [operation checks](README.md).
The case that exposed the repeated work was known before this trial.
The other cases test costs that a new dictionary inside an update might
introduce. These six synthetic pairs cannot estimate how often any case
occurs in an application. Report each one, including losses.

## Reproduce

Use a trusted copy of this revision with LF line endings and Python 3.10+
from the repository root. No downloads, history or dependencies are needed.
Choose new output paths. The writer uses exclusive creation.

```sh
trial=benchmarks/record-output/verification/trial.py
python3 -B "$trial" --out run1.json
python3 -B "$trial" --verify run1.json
python3 -B "$trial" --out run2.json
python3 -B "$trial" --report run1.json run2.json
```

## What changes

Each replay starts with 144 names in ascending insertion order, from
`row/000` through `row/143`. Name number *i* has version *i* and value
`[i]`. The second reply changes the indicated prefix. Old values remain
in the supplied dictionary. Both calls must return all 144 rows.

| Pair | Update |
|---|---|
| A-first | Change 96 rows. Row 0 gets version 144 with `["A"]`. The other 95 get version 145 with a one-element list containing 4,096 copies of the character B. |
| A-second | Exchange rows 0 and 1 of that update. Only the placement of A changes. |
| singleton | Row 0 gets fresh version 144 with `[144]`. |
| distinct-96 | Give the first 96 rows fresh, large, distinct IDs with distinct hashes. The new values are `[144]` through `[239]`. |
| collide-96 | Use the same values and different, equally distinct IDs. All 96 new IDs have the same integer hash. |
| replace-144 | Replace every ID and value with `144 + i` and `[144 + i]` respectively. |

The first two pairs hit the largest patch accepted by both implementations.
The original can skip building a temporary index when the first changed ID
is new and differs from the last. This can encode B 95 times. The fix keeps
a local map of freshly encoded values. The single change avoids that map,
96 distinct values get no extra hits from it, and full replacement takes
a separate path. The collision pair also taxes lookups in the supplied
dictionary. The script checks the intended hash counts and stops on an
incompatible runtime.

## Controls and timing

- **old** uses [before.py](before.py), the original snapshot encoder from
  `19b5cbe`. **fixed** uses [the package source](../../../speedups/snapshots.py)
  at 0.12.1. Both retain the standard JSON cycle check.
- **direct** sorts the names and builds all rows for each call. A prebound
  standard JSON encoder runs with cycle checks disabled on these known
  acyclic inputs. The already sorted names favor this control.
- **memo** knows both nonempty replies have identical names. It sorts once,
  prepares each name prefix and caches each serialized payload by version
  for the pair. It uses the same cycle-free encoder as direct. It keeps
  even retired versions until the pair ends, so it needs a different
  memory policy for an ongoing stream.

One elapsed time covers a fresh instance or local setup for the method,
the cold reply and the changed reply, including both complete ASCII byte
strings with final LF. The first answer stays live through the second.
Methods start over on every replay. Caller inputs, source loading, binding
JSON encoders, independent answers and validation are outside the clock.
Inputs stay resident and versions are supplied. Version discovery, I/O,
long streams and peak memory are outside this experiment.

Every replay, including warmup, checks both outputs byte for byte against
a separate list-based `json.dumps` reference after timing. One warmup
round is discarded. Each of 12 measured rounds rotates the six cases
and runs four method blocks per case. Within a case each method occupies
each slot three times and follows every other method three times. Each
block holds seven separately timed replays using `perf_counter_ns`. No
sample trimming, timing thresholds or cross-case averages apply.

The table gives the median of 12 block means in microseconds per pair.
Each ratio is the median of 12 same-round ratios of block means. Above
one favors fixed. The ratio can differ from dividing the displayed
medians. Scheduler noise can matter, especially near one.

## Offline checks

The script pins the SHA-256 digests of both implementation files and
the generated inputs. Timing loads the checked source bytes. The record
adds the script digest for the controls and protocol, the length and
digest of every reference reply, runtime labels and all 2,016 elapsed
times in nanoseconds. Its checksum covers the compact JSON body.

Both reading modes verify the checksum and format, local pins, rebuilt
reference answers, full schedule and positive integer samples without
running the timed methods. Use the original source revision to read a
recording. These checks catch drift and accidental corruption. They
cannot authenticate the machine, the reported times or the run itself.
