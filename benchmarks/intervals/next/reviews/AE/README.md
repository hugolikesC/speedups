# Auditing interval updates with a print queue

Run `python3 -B audit.py /path/to/interval.py /path/to/candidate.py` with
the two reviewed modules. The script checks both engines against an
independent ledger. It exits with an error on an unexpected exception,
incorrect return type, wrong answer or change to a saved reply.

## Ledger

A print job has a page count and a routing table. The incoming machine
mode adds setup work to the page count. The table selects the next mode.
A cancelled job has zero pages, consumes no work and leaves the mode
unchanged. Repetition keeps the job's original queue position.

Each reply gives the outgoing mode and an opaque record of active job
count, total work, sum of completion times, largest single job cost and
the absolute position of the first job at that cost. An empty record is
`None`. Items and nonempty records reject comparison and hashing.

The scanner accumulates completion times in order. Joining two pieces
delays every job on the right by all the work on the left. The ledger
instead weights each cost by the number of completions it contributes to,
including its own. For very large repetitions, the test uses a fixed
three-mode cycle with costs increasing by one per phase. It sums the
weights for each phase as an arithmetic progression. This gives an exact
expectation even at the maximum count.

## Structural risks

Ordinary traffic mixes previews, longer previews, repeated jobs, edits
and clearing caches. The adversarial checks warm overlapping intervals
at several scales, then edit opposite sides of a shared cut. They include
ranges with full blocks on just one side of a cut.

A second risk is mixing absolute block boundaries with boundaries measured
from a recurring range's start. At width three, positions 4 and 5 share
an absolute block but affect different leaves in the range from 2 through
182. The test changes both, edits the final partial leaf, cancels the whole
range and extends it after edits outside the previous answer.

The repetition checks reach the same cycle through different paths,
vary the starting mode, visit 35 other positions and replace the repeated
job. Both engines receive duplicate edits in order, including batches
where the last write determines whether a job is cancelled.

## Coverage and limits

The run checks 321 queries, 214 repeats, 63 replacements and 7 clears
per engine. It rechecks all 1,070 saved answer pairs after releasing the
engines. No mismatch was observed. The examples cover selected valid
streams and routing graphs. They do not exhaust cache eviction orders
or measure memory. Alternating incoming modes can displace reusable
segment summaries, and changing a central block can retire many cached
intervals at once.
