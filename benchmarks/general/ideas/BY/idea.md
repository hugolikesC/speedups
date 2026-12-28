# Share a result across a verified batch

Use this for an existing queue of requests pinned to immutable revisions.
For example, many clients can ask for the same ledger total, palette text
or product membership index between updates.

```python
from experiment import Revision, make

run = make(sum)
a = Revision((3, 7))
b = Revision((3, 8))
assert run((a, a, a)) == (10, 10, 10)
assert run((a, b, a)) == (10, 11, 10)
```

## Contract and method

One runner binds one pure, deterministic operation. Pass exact tuples of
exact `Revision` instances, sequentially without reentry. On every change
publish a fresh revision holding the entire deeply immutable input and
any varying options. Keep the same instance for repeat requests. Results
must be immutable and shareable by value. Each output tuple has one answer
per job in order. Side effects, mutable buffers, identity-sensitive consumers
and external configuration changes violate the contract.

A nonempty batch pays one first-slot read. With two or more jobs, different
endpoints immediately select direct mapping. With three or more and matching
ends, `batch.count(first) == len(batch)` checks the **entire** batch in a
built-in loop. Revisions inherit identity equality. No payload comparison,
digest or recycled numeric ID is involved. Equal-data revisions safely miss.
Checking just the ends would fail on the second example above.

Thus an accepted batch has one exact input. On the first use or a different
revision, evaluate once and replace the saved revision and result. Repeat
the result reference with tuple multiplication. A mixed batch clears both
references and runs the direct map. An empty batch preserves the slot.
There is no Python loop over individual jobs on either path. Earlier
answers survive eviction. A runner can retain one potentially large input and
result until replacement or destruction.

## Accounting

Publish one small wrapper per revision. All versioned methods share the
same queued references. The raw direct comparison omits wrappers entirely.
If batches must be created, charge N extra reference writes and buffering
delay. No advance knowledge of subsequent batches is used.

Outside the operation, dispatch takes O(N + number of batches) work and
O(1) auxiliary references beyond the output and the retained pair.

For N jobs, let E be endpoint reads, V entries inspected by tuple counts,
A accepted nonempty batches, J mixed batches, D jobs in them and F fills.
The runner adds one fallback closure, two saved references and a length
check per batch. It pays E + V job-slot reads for validation, A key tests,
F pair installations and J pair clears. Each mixed batch also calls the
direct function. All methods return N tuple slots. Each accepted batch
uses a one-slot tuple for repetition. The direct path uses two maps per
batch, including one data projection per job. The scalar cache instead
does N Python iterations, N key tests and N list appends before conversion
to tuples. Both caches start empty.

If a uniform operation costs C, the work saved inside it is
`(N - D - F) * C`. To break even this must exceed the extra setup,
validation, cache maintenance and fallback dispatch plus the **difference**
in projection and output construction costs. For unequal jobs sum the costs
of the skipped calls. Select direct mapping once for known cheap or rapidly
changing jobs. `make(len)` does this automatically. Slot counts cannot give a
machine-specific time threshold.

## Differential evidence

Run `python3 -B experiment.py` and `python3 -B check.py` from this directory.
The demonstration checks complete results against raw direct mapping, checks
instrumented call sequences and derives structural counts from the inputs.
Instrumentation is separate from the reusable methods. Each row below has
16 batches of 32 jobs, 512 direct calls and 32 endpoint reads.

| Pattern | Revisions | V | A | J | D | F | Scalar calls | Broadcast calls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Four batches per revision | 4 | 512 | 16 | 0 | 0 | 4 | 4 | 4 |
| Two runs of 16 per batch | 2 | 0 | 0 | 16 | 512 | 0 | 32 | 512 |
| Each batch ends with B,A after 30 A | 2 | 512 | 0 | 16 | 512 | 0 | 33 | 512 |
| Every job new | 512 | 0 | 0 | 16 | 512 | 0 | 512 | 512 |
| First batch uniform, then 15 late changes | 2 | 512 | 1 | 15 | 480 | 1 | 31 | 481 |

For the first row, ledger sums consume 65,536 integer entries directly and
512 with sharing. Palette conversion by `bytes.hex` produces 262,144 versus
2,048 hex characters before fan-out. Building `frozenset` indexes consumes
32,768 versus 256 catalog IDs. Both caches obtain these reductions. The
batch method moves repeated checks and output construction into built-ins.
The split row shows why a scalar cache can be preferable when changes occur
inside otherwise long runs.

For the last row, count reads of job tuple slots and integer tuple slots
by `sum` with width m. Direct reads `512 + 512m`, broadcast reads
`32 + 512 + 480 + 481m`. The first strict saving is **m = 17**.
At 16 the counts are 8,704 and 8,720. At 17 they are 9,216 and 9,201.
This metric excludes attribute accesses, writes and dispatch described
above. Forcing broadcast on stable `len` reduces calls to four yet reads
544 job slots versus 512 and saves zero payload scans.

This combines familiar one-entry memoization, constant vectors from
column-oriented execution and run-length expansion. No novelty claim.
