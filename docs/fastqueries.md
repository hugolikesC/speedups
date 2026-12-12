# Run checked nested calculations in C

If calculations can ask other questions and change their dependencies at runtime, try this engine alongside the [ordinary Python API](nested.md). It runs your calculation function in Python. It moves request validation, memoization, tracking of reads and assembly of complete result tuples into C. It offers one checked mode.

## Build once and try it

Use GIL-enabled CPython 3.10 or newer, the main interpreter, matching development headers and a local C11 compiler on macOS or Linux. Choose a new or empty output directory on a volume supporting hard links. The build uses the configured compiler or `CC`. On macOS it locates the SDK with `xcrun` unless you supply `SDKROOT`.

```python
from speedups.fastqueries import build, load

def quote(q, read, ask):
    if q < 3:
        return read(q)
    return ask(ask(2))

binary = build("queries-build")
make = load(binary)
prices = make((700, 700, 0), 4, quote)
assert prices.apply({}, (3,)) == (700,)
assert prices.apply({2: 1}, (3,)) == (700,)
assert prices.apply({1: 810}, ()) == ()
assert prices.apply({}, (3, 0, 3)) == (810, 700, 810)
prices.clear()
assert prices.apply({}, (3,)) == (810,)
```

Both suppliers initially charge the same price. The second batch switches which supplier is active. The third changes a price without asking for a reply. The fourth still sees the change. An optimizer that treated equal results as proof of equal dependencies would get this wrong.

A separate process can load your prebuilt file directly. Use a different empty directory for this example. Build again when changing interpreter ABI or platform. Loading a binary executes native code. Only load a trusted file built for this interpreter.

```sh
library=$(python3 -B -m speedups.fastqueries query-library)
python3 -B - "$library" <<'PY'
import sys
from speedups.fastqueries import load

make = load(sys.argv[1])
discount = make((1200, 5), 1, lambda q, read, ask: read(0) * (100 - read(1)) // 100)
print(discount.apply({1: 10}, (0,)))
PY
```

Try a complete [shop order](../examples/queries/README.md) to compare recalculation, an updated subtotal and both checked package implementations.

## Rules for reuse

- Pass a plain tuple of initial values, a nonnegative plain integer count of possible questions and a callable. Each input and answer is a plain integer of magnitude up to 10¹⁸, a plain string, plain bytes or `None`. Booleans and subclasses are excluded.
- Use a plain dictionary of replacements and an ordered tuple of questions. Indices start at zero. Edits and requests are checked before any edit takes effect. All edits apply before any question runs. Duplicate requests and empty batches are supported.
- The computation must be pure, deterministic and based on values and types. Use the supplied callbacks synchronously in the current thread. A question may ask only smaller question numbers. The maximum path length is 24, including cached descendants. Never retain callbacks, catch callback errors, mutate arguments or reenter an engine. Use one caller at a time.
- If a computation fails, the edits remain in effect and the cache is discarded. Retry with an empty dictionary once the cause is resolved. Calling `clear()` also drops stored answers and keeps the current inputs.
- Invalid types raise `TypeError`, invalid indices raise `IndexError`, and invalid scalar ranges, question order and depths raise `ValueError`. The engine cannot check purity or external state. It has no trusted switch.

## Where time and memory go

The [measured implementation](../benchmarks/requests/native/masked/README.md) combines each child's input bits with its parent's bits. It tracks one answer per question. Each effective change updates timestamps for the changed bits. Entry reuse checks whether any of its bits has changed since the last validation. Indices sharing a bit modulo 1,024 can cause extra computation. A path is recomputed even if it ultimately produces the same answer. The native engine keeps tracking through dense edits.

The first nonempty request reserves a table for **all possible questions**. It typically takes 40 to 160 bytes per question on the tested 64-bit build, plus stored answers, inputs and up to 8 KiB of timestamps. [Memory traces](../benchmarks/requests/native/memory/RESULTS.md) show what remains after a clear. Consider a direct loop for mostly unused question ranges or inexpensive calculations.

On the [22 most recent streams in the 50-stream trial](../benchmarks/requests/native/RESULTS.md), the sum of complete medians fell from 363.379 to 62.727 ms versus checked Python on CPython 3.13 and from 309.774 to 54.951 ms on 3.15. The simpler C memo won two streams on each version. Application-specific code won all 22. The clock starts with the extension already loaded. The observations are from one arm64 Mac. Linux execution is unverified.

In the [fresh-process basket trial](../benchmarks/requests/native/startup/RESULTS.md),
the checked native path lost to checked Python for 2, 16 and 256 updates.
At 4,096 updates it beat checked Python on both versions and lost to
trusted Python. Each worker loaded a fresh copy of a prebuilt file.

For frequent short jobs see the [prebuilt loader](prebuilt.md). Its
[fresh-process comparison](../benchmarks/requests/native/startup/load/RESULTS.md)
separates the cost of reading a new library file from that of the Python
imports needed to load it.
