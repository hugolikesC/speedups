# How much does a batch boundary matter?

**This is a niche optimization.** Uniform fan-out can move work into
built-ins when an application already queues requests for the same
immutable revision. The underlying reuse is useful more broadly. The
reviewed broadcast policy never needs fewer operation calls than its own
one-entry scalar control. Inside a uniform batch both can reuse a previous
matching revision. On mixed batches broadcast calls every job and forgets
the last result, while scalar retains it. I found no result error under the
stated contract.

## Transfer to telemetry displays

Each request computes 12 immutable min/max pairs from 96 integer samples,
one pair per eight samples. Inputs include everything that can affect the
reply. Checks compare the entire ordered sequence of batch tuples against
independent slice minima and maxima. Reuse requires pure operations and
shareable immutable values. Each row uses 576 jobs in 24 batches, starting
with cold caches. The direct control always makes 576 calls.

|Stream|Broadcast|Scalar|Payload|Local|Carry 1|Carry 2|
|---|---:|---:|---:|---:|---:|---:|
|Aligned|24|24|24|24|24|24|
|Cuts shifted by 1|554|24|24|47|24|24|
|Cuts shifted by 23|576|24|24|47|24|24|
|Alternating two revisions|576|576|576|48|576|2|
|Cycling three revisions|576|576|576|72|576|576|
|One override per batch|576|49|49|48|49|2|
|Every revision new|576|576|576|576|576|576|
|New wrappers, same payload object|576|576|1|576|576|576|
|New wrappers, equal copied payloads|576|576|576|576|576|576|

The first three rows have **exactly the same 576 jobs in the same order**.
Twenty-four consecutive revisions each appear 24 times. Move all 23
internal cuts right by d jobs, with 1 ≤ d ≤ 23. The first batch now has
24 + d jobs, the next 22 have 24 each, and the final uniform batch has
24 − d. Broadcast makes 553 + d calls. All 23 shifts were checked.
Moving just one position raises sample visits from 2,304 to 53,184.

Payload compares consecutive immutable input objects by identity after
projection, so fresh wrappers can still hit. Local builds an independent
identity dictionary for each batch and discards it immediately. Neither
compares payload contents. Equal copied inputs illustrate the limit.

## Improvement

Keep the verified uniform branch, but route both branches through the
same recency cache. A uniform batch performs one lookup and repeats its
answer. A mixed batch performs a lookup per job in order. A hit promotes
the matching entry. A miss evaluates the current input and evicts the
least recent entry if necessary.

Collapsing consecutive identical requests to a single cache access leaves
the same recency order and the same misses. Thus Carry 1 matches scalar
calls for every partition. Carry 2 can also exploit two interleaved
revisions with a fixed second pair of references. It can pin another large
input and result. A three-way cycle defeats it. Choose local deduplication
if many distinct revisions recur within each batch and transient storage
is affordable. Use direct mapping for cheap operations with little reuse.

## Accounting

All methods take the existing queue. Building it costs 576 reference
placements and the delay of batching. Publication needs one wrapper per
distinct revision used, from 2 to 576 in these streams. Raw direct mapping
could omit wrappers. Every method produces 576 ordered result slots.
Each operation visits 96 samples and constructs 12 pairs. Harness-only
oracles, counters and retained replies are excluded from dispatch costs.
Each method creates one runner. Broadcast additionally creates a direct
fallback and carry creates a lookup closure. Broadcast, scalar and payload
start with one empty key/value pair. Carry initializes two pairs, leaving
the second unused in one-entry mode.

For each stream the script reports endpoint reads E, tuple-count slots V,
uniform and mixed batch counts A and J, mixed jobs D and peak local entries.
These are structural counts from the actual input. Calls are instrumented.
Let R be scalar calls and P the calls of the policy in question.

- Direct reads and projects 576 slots. Scalar reads and tests 576, installs
  R pairs and appends 576 temporary list entries. Payload also projects
  all 576 inputs. Local uses 24 temporary dictionaries, 576 lookups,
  P insertions and releases, and 576 temporary list entries.
- Broadcast and both carry policies perform 24 length checks, read E + V + D
  job slots and repeat A one-slot tuples. Broadcast tests A saved keys,
  installs P − D pairs, clears J pairs and directly maps D jobs.
- Carry performs A + D Python lookups. Carry 1 installs R pairs. Carry 2
  makes R additional key tests and writes two pairs on each of those R
  accesses, including promotions. Each projects the payload on P misses.

For the one-position shift, E = 48, V = 23, A = 1, J = 23 and D = 553.
Carry 1 trades 554 lookups and 24 installations for 530 fewer calls than
broadcast. With 11 A jobs, one B and 12 A in every batch, broadcast reads
1,200 queue slots and still evaluates every job. Carry 2 makes two calls
but pays 576 lookups and 49 second tests. The saved operation work must
outweigh extra dispatch, validation and maintenance. Slot counts alone
cannot establish an elapsed-time advantage.

Run `python3 -B independent.py` for the standalone demonstration. Append
the reviewed `experiment.py` path to include the original three controls.
Tests also cover two randomized traces and all 341 batches of length 0–4
over four revisions with interleaved runners, empty batches, equal payloads,
cached None and saved replies checked after runner destruction.
