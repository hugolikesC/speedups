# Guarded map experiment

Start with [the results and limitations](SUMMARY.md). The pure-Python operation
in `guarded.py` has no third-party dependencies. Timing and randomized probes
choose the schedule. Neither is used to decide whether two values are equal.

~~~python
from guarded import GuardedMap
from math import isqrt

op = GuardedMap(isqrt)
answers = op([81, 25, 81])
assert answers == [9, 5, 9]
assert op.last.evaluations == 2
~~~

The optional native helper uses the same strict policy. Compile once per
process and reuse the returned class for later batches.

~~~python
from math import isqrt
from native_guard import build_type

TypedGuard = build_type()
operation = TypedGuard(isqrt)
assert operation([49, 9, 49]) == [7, 3, 7]
~~~

## Contract and behavior

Use pure, deterministic functions on stable, finite inputs. Plain lists and
tuples are retained by reference. Other inputs are materialized before jobs
run. Avoid iterators that recycle mutable rows. If supplied, `key=` is a total
function returning stable keys, evaluated up front for multi-item batches.

Identical keys and keys equal under Python dictionary semantics must have
interchangeable immutable results, including the same success or failure.
For example, `float.hex` distinguishes signed zeros even though dictionary
equality merges them. Use a bit-exact key if the sign matters. Likewise,
`repr` distinguishes `(1,)` and `(True,)`. A key that ignores malformed fields
can inadvertently hide a parsing error. Validate before grouping.

On success, the result contains one value per input position in order. The
pilot retains the first representative of each key. The tail either reuses
a result after a key match or evaluates that position directly. A speculative
text lookup only reads known entries. It cannot invoke a user function.
Fallback begins at the first unevaluated position. No position runs twice.
The number of evaluations is between the number of distinct keys and the
input length. `StopIteration` raised by a callback becomes `RuntimeError`
so Python's iterator protocol cannot silently truncate the batch.

## What limits the work

- The first 32 keys determine whether ordinary value hashing is suitable.
  Strict preflight accepts homogeneous exact built-ins. Integers span at most
  16,384 bits, strings and byte sequences at most 65,536 elements. Supported
  flat tuples contain at most eight bounded integer, text, bytes, float, bool
  or None components. Unfamiliar classes use identity while their references
  remain live. An identity table reaching 4,096 keys gives way to direct map.
- For an oversized first integer, string or byte sequence, the first callback
  runs before any table is built. Under 1.5 µs the rest runs directly.
  Otherwise the lookup uses integer width and low bits, or sequence length
  and both eight-element ends. Negative integers use width and a sign marker.
  The original values must compare equal to share a result. A collision,
  type change or exhausted table budget stops reuse.
- An ordinary, largely distinct pilot gets a full tail check when at most
  1,024 positions remain. Longer tails use six displaced 24-key windows.
  A repetitive pilot asks for one displaced 32-key block, or the whole tail
  if it contains at most 64 positions. The samples evaluate no extra jobs.
- In strict mode every additional cache wave passes structural preflight.
  `strict=False` permits skipping that check on homogeneous strings, bytes
  and flat tuples. Use it only if all those keys obey the stated limits.
  The caller still pays key extraction, input storage, and output storage.
- `native_guard.build_type()` compiles a subclass with an optional C extension
  for text and tuple checks and already-cached text lookups. Use GIL-enabled
  CPython with headers and a GCC- or Clang-style compiler on macOS or Linux.
  Unsupported cases defer to Python. No compiler is called on import.

## Reproduce

Run from `benchmarks/map-guard` in the repository. The default commands
use the standard library, the public [AdaptiveMap source](../../speedups/adaptive.py)
and the [map-limits cases](../map-limits/limits.py). No package installation
is required.

~~~sh
python3 -B check.py
python3 -B bench.py --trials 7
python3 -B tradeoff.py
~~~

The optional native commands build into a temporary directory. Run the
nine-trial benchmark on CPython 3.13 for the first stored report, or use
seven trials on CPython 3.15 for the second. Redirect stdout to a new file
to save a local JSON report.

~~~sh
python3 -B check.py --native
python3 -B bench.py --trials 9 --native
python3 -B bench.py --trials 7 --native
~~~

The equivalent explicit paths support running the benchmark from a
different checkout layout. Both positional arguments are optional.

~~~sh
python3 -B bench.py ../../speedups/adaptive.py ../map-limits/limits.py --trials 9 --native
python3 -B tradeoff.py ../../speedups/adaptive.py
~~~

## Independent checks

A [separate test suite](check_review.py) checks fresh equal and unequal oversized
values, including keys with equal signatures, a full table and a transition
to direct execution. It also checks object lifetimes and fallback behavior.
These tests passed with and without the compiled helper on CPython 3.10,
3.13 and 3.15.

~~~sh
python3 -B check_review.py
python3 -B check_review.py --native
~~~

## Reading the measurements

[timings-313.json](timings-313.json) and [timings-315.json](timings-315.json) include every trial. One warm-up
is discarded. All methods share identical, already materialized inputs with
warm Python hashes. `public_workloads.py` preserves the 11 public adaptive
benchmark fixtures. `extra` checks distinct copies of large integers and
tuple records. The [separate test](tradeoff.json) records the oversized equal-integer
case. All timing files include the SHA-256 digest of the public source.

The `public_over_native_guard` ratio compares v0.7 AdaptiveMap with the
compiled guard. The [mapper from v0.7](https://github.com/hugolikesC/speedups/blob/da704e1/speedups/adaptive.py)
is unchanged in v0.8. A large value can reflect a poor match between v0.7 and
a workload. For the wide-key case, compare the `direct` column too. The
guard recovered most of the hashing loss but took 3.38 µs versus 1.33 µs
for direct map. The optional compilation and loading cost is recorded in
`native_setup_ms` and excluded from batch totals.

The tests passed on Python 3.10.22, 3.13.18 and 3.15.3 with and without
the extension. They exercise 3,712 scheduling cases, 216 positional callback
faults, extra oversized-key errors, signed zeros, hash avoidance, forced
collisions and both capacity and speed fallbacks. The test clock forces
branches only in unit tests. Timed experiments always use the real clock.
