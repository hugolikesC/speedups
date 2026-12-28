# Run only the work that can affect the requested result

A script can often tell which fields a job changes long before it computes
their values. Start at the requested outputs and inspect job descriptions
backwards. Skip irrelevant jobs, narrow others to just their live outputs,
then run the retained work once in its original order. Nothing from an
earlier invocation is needed.

## Example

```python
from experiment import Publish, demand, mask

page = Publish()
jobs = [(0, "draft"), (0, "A & B"), (1, (0, 0))]
want = (1, 0, 1)
demand(jobs, mask(want), page.writes, page.reads, page.run)
answer = tuple(page.values[i] for i in want)
text = "A &amp; B"
assert answer == (text + "\n" + text, text, text + "\n" + text)
```

The second assignment supplies all the text the last job needs. The first
string never needs escaping. The caller gathers outputs in the original
order, including duplicates.

## Contract and proof

Use a stable, already indexable sequence and modest nonnegative slot IDs.
Each job acts on the previous state. Only the requested final values are
observable. All operations must be total, with no external effects, hidden
dependencies or observable intermediate writes.

* `writes(job)` returns a bit mask W covering every slot the job can change.
* `reads(job, S)` covers all old slots that can influence outputs S within W.
  Both masks must come from cheap, reliable metadata available before running
  the job. Extra reads are safe. Include the old value of any output that
  might pass through unchanged.
* `run(job, None)` performs the original job. `run(job, S)` must agree on S
  with full execution on any state with the same declared inputs. It must
  preserve slots outside W. Other slots in W can be left unspecified.
  Use `project=False` for whole jobs only.

If N is needed after the job, only H = N ∩ W matters inside it. Empty H
proves the job irrelevant. Otherwise ask for S = H or widen to S = W.
The prior demand is (N ∖ H) ∪ reads(job, S). Agreement on that set implies
agreement on N after replay. Induction proves correctness, even when the
planner stops early and runs an unexamined prefix directly. Empty demand
lets it discard that prefix altogether.

A conditional store illustrates the risk. Assign 7 to x, then assign 9 only
if a flag is true. If the flag is false and the second job declares only
the flag as an input, pruning can leave the initial 0 in x. `check.py`
reproduces this error and verifies the correct declaration including x.

## One-call costs

The default starts with four credits. Each inspected job costs one. Dropping
a job or part of one refunds four, capped at eight remaining. A cut saving
less than one eighth of the declared slots is widened to full execution
without a refund. These choices are heuristics. With P probes and C cuts,
`P <= min(len(jobs), 4 * (1 + C))`. Four initial full hits exhaust the
budget. A suffix with many useful cuts can require a complete reverse pass
before the first calculation.

There is no graph, index or persistent cache. A contiguous output range
takes one mask expression. Otherwise packing Q requested IDs takes Q shifts
and unions. Each probe reads one descriptor, computes W and intersects it
with demand. Each hit also asks for inputs and updates demand. A prospective
partial hit costs two population counts under the default. Consecutive full
jobs share a span. At most `min(P, 2*C)` records hold endpoints and optional
masks. Integer operations scale with the highest slot in machine words.
Use direct execution for streaming input, huge sparse IDs, or effects that
would require executing jobs to discover.

Break-even requires the skipped work to pay for packing, probes, dependency
lookups, span storage and replay, and any extra indexing of partial results.
The credit bound limits probes in terms of cuts. A cut need not pay for
itself.

## Reproduction and counts

Run `python3 -B experiment.py` and `python3 -B check.py` on Python 3.10+.
Each strategy starts with fresh state and the same synthetic inputs. Direct
runs the full kernels in order. Whole can drop entire jobs. Unbounded also
projects individual results. Bounded adds the credit and widening rules.

| Case and unit | Direct | Whole | Unbounded | Bounded | Bounded write / read checks | Stored spans |
|---|---:|---:|---:|---:|---:|---:|
| Strip sample bytes | 6,720 | 4,224 | 1,344 | 1,344 | 10 / 5 | 5 |
| New base sample bytes | 7,744 | 1,024 | 1,024 | 1,024 | 1 / 1 | 0 |
| Fragment characters | 11,892 | 4,590 | 4,590 | 4,590 | 21 / 9 | 3 |
| Route predecessor values | 2,880 | 2,880 | 675 | 675 | 15 / 15 | 15 |
| All lanes | 2,880 | 2,880 | 2,880 | 2,880 | 4 / 4 | 0 |
| One hole sample bytes | 10,240 | 10,240 | 10,080 | 10,240 | 4 / 4 | 0 |
| Dry end additions | 24 | 4 | 4 | 24 | 4 / 4 | 0 |
| Cheap additions | 24 | 4 | 4 | 4 | 24 / 4 | 0 |

* Compositing ten layers produces all 64 pixels. Opaque writes hide older
  samples. Blends need the previous pixel. Projection reduces 420 pixel
  calculations to 84 across five jobs. A final opaque base can discard the
  entire earlier program after one probe.
* Building three requested fragments, including a repeat, runs 9 of 21
  jobs. Escape input falls from 3,656 to 1,199 characters and joined output
  from 8,236 to 3,391. Joins read 8 references instead of 16, with another
  8 examined for masks. Character counts exclude internal string passes.
* Routing uses two 64-slot buffers and 15 rows of 64 tolls. Each lane takes
  the minimum of three previous values with clamped edges. One destination
  needs 225 of 960 cells. A specialized solver in `check.py` derives the
  same 225 cells by geometry alone. All destinations save nothing.
* Omitting one pixel from ten full blends would require 630 individual bit
  visits for just ten saved pixels. Widening declines this trade. The two
  addition cases reverse the same groups of updates. A dry suffix misses
  20 possible skips. The opposite order pays 24 probes to avoid 20 cheap
  additions. These are work counts. No elapsed speedup follows from them.

Common setup includes the input descriptions, payloads and fresh destination
storage. Each strategy gathers Q results. The bounded examples pack full
ranges directly or insert 3 fragment IDs, 1 destination, 63 pixel IDs or
1 counter ID. The printed columns separate jobs, output slots, work units,
metadata calls, saved spans, partial jobs and individual bit visits. The
last two columns count references for masks and joins. Counting itself is
test instrumentation.

The checks exhaust 16,000 small plans, poisoning omitted outputs and checking
order, planning bounds and exact results.

## Prior work

This combines established backward liveness analysis, dead-store elimination,
program slicing as studied by Mark Weiser, and projection pushdown. The
bounded pass applies those ideas to an existing job list. No novelty is claimed.
