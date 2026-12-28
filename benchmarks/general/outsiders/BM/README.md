# Texture residency planning

This application uses the **admit** operation from trial BM to answer a
memory allocation question. A scene editor wants to know which textures
it could keep resident alongside its existing buffers. It tries textures
in priority order and skips any that would exceed the pool during decoding.
An accepted texture stays resident. Its temporary workspace is immediately
reusable. There is one decoder, no fragmentation and no eviction.

## Input and output

The pool contains 128 MiB. A row holds the resident size in KiB and the
pool size minus the temporary workspace required for that texture, also
in KiB. Each setting gives the memory already occupied at the start of
an independent planning run. The output lists accepted zero-based indices
with cumulative **new** resident memory after each acceptance.

For example, with initial load 4 and rows (6, 10), (8, 9), (2, 12), the
first texture just fits. The second would take total usage to 18 against
its limit of 9. The last fits at 12, so the answer is ((0, 6), (2, 8)).
Limits can fall as well as rise through the priority list because scratch
requirements vary independently of priority.

Both cases use the same 96 synthetic RGBA textures, with dimensions from
256 to 1,024 pixels in steps of 64. Resident space rounds up to 128 KiB
pages. Scratch space uses one such page per 256 KiB of raw pixels, rounded
up, plus two to nine pages. Each case has 64 requests.

* **Ordinary** models one editor session. Buffer allocations and releases
  move the background load in 4 KiB increments. Most changes are small,
  with occasional larger adjustments. Proposed texture sets are previews
  and do not change the next input.
* **Adverse** models separate workers starting with unrelated loads across
  the whole pool. A worker with little space may reject most textures.
  Requests can jump across many different decisions.

This changes the source of both the constraints and the query order from
deadline scheduling. Memory ceilings vary with each asset. Background
load drifts or jumps independently of any schedule.

## Specialist

All setup is local to a call. Rows must have positive sizes. The specialist
computes the greatest common divisor of the sizes and the differences
between ceilings and the first ceiling. This unit divides every possible
sum of accepted sizes. Two loads giving the same whole number of units
below the first ceiling also give the same number below every ceiling.
They therefore make identical decisions in sequence. Only complete
answers are cached, keyed by that first headroom rounded down in units.

For a new key, a binary search finds the largest prefix that fits in full.
Its index stores the running maximum of cumulative size minus ceiling.
A prefix fits exactly when that maximum is at most the negative starting
load. The first failure is known, so scanning resumes after it. A suffix
maximum of ceiling minus size allows an early stop when nothing else
can fit. Neither index needs later requests.

Setup takes two linear passes. Each new key takes a logarithmic search,
a copy of the accepted prefix and up to a full remaining scan. Retained
space includes both indexes and the distinct answers. Irregular sizes
can reduce the unit to one. Many distinct loads and an early failure
followed by a long viable suffix can leave little work to skip.

Run `python3 -B check.py /path/to/trial.py` with the BM trial file.
The check compares full tuple contents and types against a separate
memory simulation and verifies retained answers after subsequent calls.
