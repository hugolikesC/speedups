# Composable byte scanners

A deterministic scanner reads one byte, changes state and adds an integer
score. A summary records the result for **every** possible starting state.
This lets a caller reuse the summary of an unchanged block after an edit
changes the state entering that block. The caller chooses how to store
blocks and which summaries to recombine.

## Count CRLF pairs across a cut

From this directory, use Python 3.10+ and its standard library.

```python
from scanner import compile_scanner

# State 1 means the preceding byte was CR.
transitions = tuple(tuple(int(b == 13) for b in range(256)) for q in range(2))
costs = tuple(tuple(int(q == 1 and b == 10) for b in range(256)) for q in range(2))
scan, merge, direct = compile_scanner(transitions, costs)

left, right = b"z\r", b"\nA\r\n"
assert scan(right) == ((0, 1), (0, 2))
whole = merge(scan(left), scan(right))
assert whole == scan(left + right)
assert whole[0] == direct(left + right) == (0, 2)
```

The first LF of the right block contributes only when that block starts
in state 1. The left block ends in that state. For a one-off answer,
`direct(data, initial_state=0)` runs just one trajectory.

## Contract and limits

* Pass two plain tuples with the same number S of rows, from 1 to 16.
  Each row is a plain tuple of 256 plain integers. For state q and byte b,
  the step adds `costs[q][b]` and moves to `transitions[q][b]`. States
  run from 0 through S−1 and scores use signed 32-bit values.
* `scan(data)` returns a tuple of S plain pairs. Its entry q equals
  `direct(data, q)`, a pair of end state and total score. The empty
  summary is `tuple((q, 0) for q in range(S))`. Data must be plain
  `bytes`. Booleans, subclasses, mutable buffers and integer coercions
  are excluded.
* `merge(left, right)` validates **both complete summaries**, including
  unreachable entries. Each pair must contain a valid state and a signed
  64-bit score. Use summaries of the same scanner. The tuples carry
  no table identifier or byte length. The two implementations can
  exchange these tuples freely for matching tables.
* Wrong types raise `TypeError`. Invalid dimensions and state numbers
  raise `ValueError`. Out-of-range scores, overflowing sums and inputs
  longer than 2³² bytes raise `OverflowError`. Platform and available
  memory may impose smaller limits.

If `left[q] = (r, a)` and `right[r] = (s, b)`, the result at q is
`(s, a + b)`. Determinism gives that same path on the concatenation.
Three blocks visit the same successive states and sum the same three
scores in either grouping. For streams of at most 2³² bytes, every
contiguous segment total lies in [−2⁶³, 2⁶³−2³²], so every grouping
is safe. A merge also accepts longer represented streams when its sums
fit. Beyond the guaranteed domain, different groupings can encounter
overflow at different intermediate steps.

## Optional C11 extension

Use a trusted local checkout with regular GIL-enabled release CPython
3.10+, matching development headers and a C11 compiler on macOS or
Linux. The source uses the public CPython API. Build for the active
interpreter and architecture. The helper uses `cc` or a trusted `CC`,
requires local hard-link support and refuses to overwrite an existing
library.

```sh
python3 -I -B -S check.py
python3 -I -B -S check.py --build
out=$(mktemp -d)
lib=$(python3 -I -B -S build.py "$out")
python3 -I -B -S -bb -X dev check.py "$lib"
```

The first check needs no compiler. The second builds in temporary storage.
The last commands keep a local binary for explicit use. In an application
pass that path to `scanner.load(path)` to obtain the native factory. To
build once inside Python instead, use a new output directory.

```python
from build import build
from scanner import load

compile_native = load(build("bytewalk-local"))
scan, merge, direct = compile_native(transitions, costs)
```

Importing `scanner` neither builds nor loads an extension. Loading a
binary executes native code, so use only a trusted build. Rebuild when
changing interpreter ABI.

## Implementation and checks

The native table occupies 2,048 bytes per state plus metadata. Each
64-bit entry contains its destination and biased signed cost. Adjacent
states for the same byte are contiguous. The native direct path performs
one table lookup per byte. The all-state path advances independent walks
in the same byte loop with a fixed inner width. If every byte permutes
the states, distinct starts never meet. Otherwise both implementations
periodically group current endpoints. Paths at the same state receive
the same future increments, preserving separate prefix scores. This
helps when many paths converge early. If paths stay separate, the scanner
still follows all of them. Call and tuple construction costs can dominate
on tiny inputs.

Worst-case scan work is O(S × bytes) plus O(S) to return the summary.
Merge takes O(S) and direct takes O(bytes + 1). Neither scan copies the
whole input into scratch space. Native functions share an immutable
table with independent lifetimes. Each native call keeps its own working
state, releases the GIL for each complete 64 KiB span and checks Python
signals between spans.

The checker compares against separate scalar table lookups at all state
counts, exercises changing and converging paths, split points, mixed
reductions, span boundaries, malformed arguments, signed limits,
concurrent calls and acyclic release. Repeated doubling tests a logical
2³²-byte boundary without allocating a multi-gigabyte input. The
`--sanitize` flag on `build.py` enables AddressSanitizer and
UndefinedBehaviorSanitizer for development with a matching runtime.
Load that build in a sanitizer-enabled interpreter or launcher. The
checks establish agreement on these cases and make no timing claim.
