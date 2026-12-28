# Transfer review of AG’s single-trace reuse

**Verdict — a useful niche optimization.** The replay argument survives
branch changes. The gain depends on consecutive agreement across the entire
trace. With a changing label after an expensive packing calculation, the
original did all 48 solves. A one-entry cache before that read needed one
solve, even though all 48 answers were different.

## Application and competing methods

A picking report reads a 64-byte manifest of 32 positive weight/value pairs.
A capacity of 64 is the version. A descending 0/1 knapsack recurrence finds
the highest value and chooses the smallest selection mask on ties. Keeping
the old solution on a tie excludes the highest differing bit. The resulting
value determines the label band, so the second read depends on the solve.
Each eight-byte reply contains the two-byte value, four-byte mask and two
current label bytes.

All policies start cold per stream and get the same 48 fresh manifests and
label inputs. The source supplies one record pair per job and constructs the
two-byte label on demand. There is no catalog scan or index. Each policy
performs **96 real lookups**, in exactly the same role order.

* Direct solves every job. Trace is the inspected `Last` with its defaults.
* Project wraps the original resolver, replacing the hidden stamp by empty
  bytes. It still calls the source on every read. This is valid because the
  builder can observe only version and payload. An equal payload prefix
  forces the next role or return. At a differing payload, the refreshed
  prefix still supplies exactly the direct reads. This changes the stamp
  policy and would be unsuitable if stamp invalidation itself were required.
* Stage caches a pure intermediate by exact version and manifest, then always
  performs the dependent read and assembles a fresh report. The one-entry
  version isolates the choice of cache boundary. The two-entry FIFO tests
  alternating keys. Both use the same 320-byte ceiling and store at most two
  input records. They require an exposed pure stage. Trace works across an
  opaque builder.

## Measurements

Counts below are **capacity cells visited**, one candidate comparison per
cell. Each solve also initializes 65 slots, processes 32 items and writes a
six-byte plan. The script counts successful updates separately.

| 48-job stream | Direct | Trace | Project | Stage 1 | Stage 2 |
|---|---:|---:|---:|---:|---:|
| Stable data | 89,472 | 1,864 | 1,864 | 1,864 | 1,864 |
| Fresh stamp only | 89,472 | 89,472 | 1,864 | 1,864 | 1,864 |
| Changing final label | 89,472 | 89,472 | 89,472 | 1,864 | 1,864 |
| Alternating manifests and bands | 89,472 | 89,472 | 89,472 | 89,472 | 3,728 |
| 48 distinct manifests and stamps | 89,472 | 89,472 | 89,472 | 89,472 | 89,472 |

A trace hit also avoids assembling the final eight bytes. On stable data
Trace assembles once and Stage assembles 48 times. Direct and Stage always
assemble 48 replies. Project adds 48 resolver wrappers and 96 replacement
pairs per stream, even on bypasses. Peak charged bytes were 80 for Trace,
78 for Project, 71 for Stage 1 and 142 for Stage 2 with two keys. These
counts exclude metadata and caller-retained outputs.

| Stream and policy | Field checks | Bytes compared at most | Log slots / prefix replays | Stores / drops |
|---|---:|---:|---:|---:|
| Stable, Trace | 235 | 3,243 | 2 / 0 | 1 / 0 |
| Reissue, Trace | 36 | 36 | 36 / 12 | 12 / 12 |
| Reissue, Project | 235 | 3,149 | 2 / 0 | 1 / 0 |
| Labels, Trace | 84 | 864 | 36 / 24 | 12 / 12 |
| Labels, Stage 1 | 94 | 3,055 | 0 / 0 | 1 / 0 |
| Alternating, Stage 2 | 140 | 4,550 | 0 / 0 | 2 / 0 |
| Unique, Trace | 36 | 36 | 36 / 12 | 12 / 12 |
| Unique, Project | 48 | 792 | 36 / 12 | 12 / 12 |
| Unique, Stage 2 | 186 | 6,045 | 0 / 0 | 48 / 46 |

On each zero-hit Trace stream, six declines trigger 30 direct bypasses.
Prefix replays incur the same number of sizing visits. Direct has no cache
maintenance. Each stage insertion sizes three fields, each eviction retires
three fields and shifts at most one remaining entry. There is no promotion
on hits. Setup is one empty lane or list, with no training pass.

**Break-even and limits.** On label churn, 47 avoided solves must pay for
94 field checks, one store and dispatch. On unique work, all policies do
the same solves and joins. Trace's early stamp rejection bounds comparisons
more tightly than Project. Stage 2 pays for nearly two unsuccessful key
comparisons per job. Prefer direct execution on known one-use manifests.
The two-entry result depends on reuse distance. A rotation of three keys
defeats that FIFO. The counts establish work avoidance only.

## Reproduction

Run from this directory with CPython 3.10 or newer.

```sh
python3 -B independent.py
PYTHONPATH=../../global/AG python3 -B independent.py --with-trace
```

The first command is standalone. The second adds the inspected implementation
and its projected variant. The script compares complete ordered read lists
and every saved reply after the engines leave scope. It also checks 2,187
small packing instances against all 32 subsets and, with Trace, 384 jobs
with repeated roles, missing obsolete branches, version changes, oversized
values and two byte budgets. No ordering or saved-reply discrepancy arose.
