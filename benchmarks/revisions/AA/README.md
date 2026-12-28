# Whole-document engine audit

`audit.exercise(make)` checks a factory that accepts `scan` and `merge`. Each
`engine.apply(data)` receives a complete plain `bytes` snapshot and must produce
the abstract value of `scan(data)`. A mismatch raises an exception. A pass
returns integer counts of engines, snapshots, input bytes, saved answers and
engines checked for immediate release.

```python
from audit import exercise

class Rescan:
    def __init__(self, scan, merge):
        self.scan = scan

    def apply(self, data):
        return self.scan(data)

print(exercise(Rescan))
```

Run `python3 -B check.py` in this directory to replay the rescan, a chunk cache
and deliberately faulty controls.

## Oracle

Four clients interleave calls with distinct, unhashable callbacks. Each boxed
answer contains its client's identity and canonical bytes. The audit checks
both against the original snapshot, without using the engine's chunking.
The boxes reject attribute access, equality, truth testing and hashing.
The four encodings give different meanings to an absent box.

| Encoding | Canonical bytes | When the answer is `None` |
| --- | --- | --- |
| exact | Original bytes | Never |
| empty | Original bytes | Empty input |
| nul | Collapse each run of zero bytes to one zero | Any nonempty all-zero input |
| stop | Original bytes until an absorbing result occurs | Any input containing `0xff` |

Merge concatenates decoded words in order and encodes again. In `nul`,
`None` decodes to one zero. Collapsing runs within pieces preserves the result
of collapsing after concatenation. In `stop`, either absorbing operand makes
the result absorbing. Empty input acts as the identity in every encoding.

The corpus includes every single byte, all words of lengths 2 through 5 over
`{0, 128, 255}`, repeated blocks, duplicates, reversions, boundary edits,
shifts and replacements. Local random streams use seeds 1 and 2. The largest
snapshot has 196,609 bytes. The audit rechecks the preceding answer on each
call and saved answers after engine destruction and after all clients retire.

On regular CPython, cyclic GC is disabled for the run and its previous setting
restored on exit. Weak references check immediate release of both callbacks
and of engines that support weak references. After the audit drops its saved
answers, the shared owner of each client's boxes must also be gone. Run in
isolation since the GC setting is process-wide. Free-threaded builds and
other interpreters skip these lifetime checks.

## Bounds and limitations

For a word of length *n*, encoding and comparison use linear work except
for zero-run collapse, which uses at most logarithmically many linear passes.
Merge copies up to the combined operand length. Apply these costs to all
callback inputs and repeated checks. Left-folding tiny chunks can incur
quadratic copying. Extra audit storage is linear in the largest snapshot
plus retained input and answer bytes, excluding engine state.

Finite cases cannot establish correctness for every stream, enforce an
engine's memory bound, expose every inspection of a value or detect cycles
that retain none of the observed objects.
