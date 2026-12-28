# Independent audit of comparison policies

Test a single `policy.py` or the entire A through AA roster with new
deterministic programs. The audit can expose correctness failures,
excess retention and avoidable solver work. It uses no clocks,
application fixtures or recorded experiment results. It has no role
in [choosing a policy](../PLAN.md).

## Run

Use Python 3.10+ in this directory. The scripts need only the standard
library. Load only trusted Python files. An audit executes the submitted
code in the current process.

```sh
python3 -I -B -S -bb check.py
python3 -I -B -S -bb audit.py --all --out local.json
python3 -I -B -S -bb audit.py --all --verify local.json
python3 -I -B -S -bb audit.py --all --replay local.json --details
python3 -I -B -S -bb audit.py --candidate ../policies/A/policy.py --details --out one.json
python3 -I -B -S -bb audit.py --candidate ../policies/A/policy.py --replay one.json
```

- `check.py` tests the audit with an independent comparison counter
  and temporary mock sources only. It includes a 128-answer cache,
  a 129-answer cache, missing and broken modules, invalid factories,
  an out-of-domain solver call, a shared-state bug, an escaped solver,
  falsey replies, wrong result types and damaged records.
- `--all` looks for exactly 27 paths of the form
  `../policies/CODE/policy.py`. `--candidate PATH` takes a new
  self-contained source with the same interface. No path enters a
  recording. Missing files have a null pin and remain unavailable.
- A fresh run prints issue details and returns status 1 for any missing,
  failed or nonconforming slot. Advisory observations alone do not cause
  failure. Optional `--out` writes a new file, including failure records.
  No recorded results are overwritten.
- `--verify` recomputes the driver and policy hashes and independent
  reference, then checks the record checksum, roster, counts and issue
  positions without running the policies. `--replay` also executes the
  same sources and requires exact agreement of every row, including
  recorded failures. Both return zero on successful verification, even
  for a faithful record of failing policies. The runtime string is
  informational across interpreters. Digests identify inputs and
  records but do not authenticate a run.

## Contract and coverage

`make(solve)` returns a callable for one online stream. A setting is
a plain integer from 0 through 2⁶³−1. A solver can observe it only via
the six rich comparisons against exact integers, in either operand
order. Bounds may be arbitrarily large or depend on earlier branches.
The answer is a deterministic immutable value determined by those
observations alone. Policies cannot rely on reply truth, equality or
hashability. They may keep at most 128 completed answers between
requests plus bounded metadata.

[The probes](probes.py) include 17 groups, 125 streams and 16,896
settings. Every stream contains 96 or 384 requests. The isolated group
tests six operators in both operand orders at nine thresholds, including
both endpoints, 2⁵³+1 and bounds far outside the input range. A
`left` label puts the setting on the left. Other groups cover
branch-dependent thresholds, chained comparisons, short circuiting,
equality holes and repeated comparisons. Distinct engines see the same
settings interleaved with reversed call order. The programs include
zero-comparison, single-comparison, hot, scattered and 129-region
traffic. Counts on these probes have no population weighting.

Compare every reply immediately to solving with the actual integer.
Check exact built-in types recursively so `0`, `False`, `b""`, `""`,
`None` and `()` remain distinct. Opaque test values forbid equality
and hashing. Some are falsey and others reject truth tests. The oracle
compares their private test tags. Outside lifetime checks, save all
replies and check them again after engine release.

## Read the evidence

For each complete group, `--details` shows total solver calls and
source comparisons beside their direct counts. The first number is the
policy's work. `setup` counts calls made during construction. `traced`
and `traced_checks` count calls and comparisons using non-plain-integer
arguments. These subsets are included in the totals. A pure program
also computes the number of comparisons executed on its branch.
Instrumentation records that count and passes just the reply to the
policy. The self-test independently verifies those counts using a
restricted witness on every direct setting. The direct reference uses
126,202 source comparisons in total.

This accounting excludes internal policy comparisons, proxy dispatch,
lookup, allocation and other overhead. An extra call can be cheap.
A single traced call can be expensive. The advisory flags identify more
calls or source comparisons than direct evaluation and tracing without
a reduction in call count. None establishes elapsed speed.

Three capacity streams return fresh weak-referenceable opaque objects.
They cover distinct wide intervals, paired settings in each interval
and transitions between sparse and repeated visits. The observer drops
each reply before checking retention, including after construction.
If more than 128 objects remain, it forces collection before flagging
an excess. It records the final live count and the live replies and
solver after dropping the engine and collecting again. Post-release
survival is advisory because object lifetimes can depend on the runtime.
This can detect excess live answer objects in those streams. It cannot
prove a bound on all possible inputs, references to one shared object,
metadata or allocated bytes.

An issue names the stream, phase and, for a request, its zero-based
position and setting. A mismatch records both values with distinct
encodings for bytes and opaque tags. A raised exception records its
class. A non-callable factory result, an invalid plain solver argument
or a measured retention excess is a contract violation. The audit
keeps the first issue for each group, counts skipped batches and
continues with the next group. It excludes incomplete groups from
work counts. Passing finite probes is evidence about these inputs
and cannot establish a general correctness proof.
