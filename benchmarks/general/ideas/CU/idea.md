# Reuse consecutive map outputs by recording which tasks read each value

A preview renderer, an indexer and a purchase planner can all replace
`direct(build, tasks, source)` with the same call to a retained `LastMap()`
instance. The caller supplies no change list, dependency graph, hashes or
version numbers. A batch of eight outputs shares one validation per distinct
input key. A bit per reader lets one output change without rebuilding its
seven neighbours.

## Contract

* `tasks` is an ordered immutable tuple. The builder takes one task and a
  one-argument lookup. It is total, deterministic, and has no observable
  effects. All varying inputs reach it through the task or the lookup.
  It cannot inspect or retain the lookup. The builder and any bound
  configuration must keep the same meaning while their identity is stable.
  Replace the callable when its implementation or configuration changes.
* The lookup is equivalent to `source.get(key)` on a plain dictionary.
  Use immutable keys with stable equality and hashing. Missing and present
  `None` mean the same thing. The mapping can change between calls, including
  in place. During a call it is fixed. Calls are sequential.
* Tasks, lookup values and answers are deeply immutable. Results are
  observed by value in order, including duplicates. Identity changes are
  conservative invalidations. The method keeps strong references and
  compares with `is`, so neither recycled object IDs nor hash collisions
  can authorize reuse. Mutation inside a retained object violates the
  contract. For example, appending to a stored list could leave its cached
  length stale.

## What is reused

The first job and every change of callable or task tuple identity execute
all tasks. Each group of up to eight records `key -> (value, reader mask)`
on demand. A second reader shares that value and sets its own bit. All
subsequent jobs first compare the two identities. For a compatible job,
read each recorded key once per group and OR the masks of changed values.

A task with a clear bit must follow its previous execution. Its first read
sees the same value. Given the same prefix of reads, the next key or
termination is the same. Induction covers conditional reads and missing
keys. If no bit is dirty, return the exact previous tuple. Otherwise copy
clean answers by reference into a new tuple. Keep clean groups intact.
In an affected group remove **all** dirty readers from every mask and drop
empty entries. Every remaining value is current because any changed value
would have marked all its readers. Rerun just the dirty tasks, recording
their new paths. This also removes obsolete dependencies.

If every task is dirty, execute directly and discard the cached answers
and guards. Keep just one changed key from each of the first, middle and
last groups, deduplicated. While all those values keep changing, refresh
the probes and stay direct. Any stable probe triggers cold recording.
These probes can only decline reuse. They never validate an answer.

## Reproduction

Run `python3 -B experiment.py` and `python3 -B check.py` here with Python
3.10+. Both paths use the same pre-generated snapshots and kernels. The
audit counts calls and checks the entire ordered tuple on every job.
The separate check also reconstructs masks over 81 branch/input combinations,
tests missing values, reordering, A→B→A changes, fresh equal objects,
two engines, empty jobs, saved answers and recovery from direct mode.

Each row covers 12 jobs × 96 outputs, **including the cold job**. The
renderer changes one tile on eight transitions. The index alternates draft
creation, edits to a hidden base and draft removal. The planner changes
supplier price lists and item assignments. Counts are work units, with
direct execution first in each pair.

| Workload | Builder calls | Kernel work | Logical reads | Actual source lookups |
| --- | ---: | ---: | ---: | ---: |
| Image thumbnails | 1,152 → 104 | 294,912 → 26,624 pixels read | 1,152 → 104 | 1,152 → 1,160 |
| Positional index | 1,152 → 103 | 73,728 → 6,592 tokens indexed | 2,296 → 202 | 2,296 → 2,307 |
| Purchase cost curves | 1,152 → 198 | 221,184 → 38,016 pack choices | 2,304 → 396 | 2,304 → 1,443 |
| Scattered edits | 1,152 → 228 | one lookup per call | 1,152 → 228 | 1,152 → 1,284 |
| Churn, clones or trap, each | 1,152 → 1,152 | one lookup per call | 1,152 → 1,152 | 1,152 → 1,278 |

Kernel units follow from 256 pixel accesses, 64 token visits or 48 demands
× 4 offers per call. Logical reads are builder requests. Actual lookups
include all validation and direct calls, and count a shared recorded
lookup only once per group. Test instrumentation and input generation
are external to both algorithms.

| Cache work | Validations | Traced reads | Prune visits / entries carried | New groups | Tuple slots / copied | Peak guard entries, resting / during rebuild |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Image | 1,056 | 104 | 64 / 56 | 20 | 864 / 760 | 96 / 104 |
| Index | 2,105 | 202 | 109 / 98 | 19 | 768 / 665 | 192 / 207 |
| Purchases | 1,213 | 396 | 185 / 68 | 32 | 1,152 / 954 | 113 / 141 |
| Scattered | 1,056 | 228 | 1,056 / 924 | 144 | 1,152 / 924 | 96 / 192 |
| Churn, clones or trap, each | 126 | 96 | 0 / 0 | 12 | 1,152 / 0 | 96 / 96 |

Each cold job runs 96 builders and fills 96 tuple slots and 12 guards.
Image, index and purchases initially trace 96, 192 and 192 reads and
fetch 96, 192 and 108 distinct group entries respectively. Every series
pays 24 callable/task identity tests. The first four rows check 132 group
masks apiece. The last row checks 12 groups, then 30 probes, updating 33
probe entries over 11 direct jobs. Direct execution always fills 1,152 slots.

## Limits and break-even

For each traced read charge a local dictionary lookup, mask update and
pair write. Charge each validation a source lookup, identity test and
possible mask union. Rebuilding a dirty group visits all its old entries
and writes each survivor once before recording. A partial hit still
assembles a full tuple. Space at rest covers the task tuple, callable,
one result tuple and one record per distinct group/key pair, including
their referents. Rebuilds can hold both generations at once. Large inputs
and large retained results can dominate memory.

Reuse pays when the skipped kernel work plus net saved source lookups
and tuple slots exceed tracing, validation logic, grouping, pruning,
copying and retention costs across **all** jobs. For the image stream,
1,048 omitted kernels and 288 avoided slots must pay for eight extra
source lookups and the listed overhead. Cheap reads alone can lose even
with many hits. Scattering one edit in every group saves 924 calls but
adds 132 source lookups and visits 1,056 old entries.

Full turnover and fresh equal tuples both defeat identity reuse. The trap
changes everything once, then only the last item of every group. All probes
keep changing, so ten jobs miss 84 potential reuses each. The fallback
bounds repeated tracking costs at the expense of these missed opportunities.
No wall-clock speedup follows from the counts.

Related approaches include memoization, spreadsheet dependency tracking,
incremental builds and self-adjusting computation. The experiment combines
read tracing, fixed-width reader masks and a direct fallback for one
previous generation. It makes no priority claim.
