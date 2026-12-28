# Editable label queue audit

Run `python3 -B audit.py /path/to/interval.py /path/to/candidate.py` on
reviewed, trusted modules. The script checks both evaluators against a
separate oracle, reports operation counts and exits unsuccessfully on a
mismatch.

## Model and oracle

Each print job has a quantity and an alignment that divides the roll
capacity. The incoming state counts positions already used on the current
roll. The printer skips blank labels up to the next aligned position,
feeds the requested quantity and delivers the batch to its bin. Each fed
position costs one work unit, each completed roll adds seven, and delivery
from zero-based queue position i costs i + 1. A repeated job always uses
its original bin.

The ordered summary records job count, total work, wasted labels, sum of
completion costs and the first and last jobs' positions and entering states.
Joining two summaries adds the left work to the completion cost of every
job on the right. Reversing the pieces can change the result. Immutable
wrappers reject comparisons and hashing.

The oracle scans an absolute feed cursor without calling either callback.
For repetitions, the cursor after the first job advances by a fixed stride
equal to the quantity rounded up to its alignment. After another roll
capacity of jobs, the cumulative number of completed rolls increases by
exactly that stride. Summing these arithmetic progressions by residue
class permits an exact check through 2⁶³ − 1 visits. The oracle also checks
short repetitions against literal expansion.

## Checked sequences

| Sequence | Queries | Repeats | Replacements | Clears |
|---|---:|---:|---:|---:|
| Ordinary queue | 49 | 24 | 24 | 3 |
| Adversarial cases | 321 | 107 | 32 | 3 |

The ordinary queue mixes edits, complete runs, short ranges and reprints.
The adversarial cases move edits across a block boundary. Adding a whole
roll changes the contribution while preserving the next state. Other edits
change the state reaching an unchanged suffix. The checks also cover a
transient entering a 12-state cycle, rotating starts, duplicate edits,
clipped final blocks, overlapping reads, eviction pressure, an empty queue
and independent instances.

Both evaluators matched all 563 operations apiece. The script rechecks all
501 saved replies per evaluator after releasing its instances. These are
bounded examples. In particular, five rotating starting states can displace
one another from four stored paths. Short runs that stop before the shared
cycle boundary may then need repeated prefix assembly. The audit checks
the resulting values and leaves resource costs unmeasured.
