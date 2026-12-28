# Saving large states only at requested versions and forks

A batch of requests selects versions in an immutable parent forest. Each
change is deterministic, and its parent has a smaller ID. If an intermediate
version has just one needed child and no reader, that child can consume the
state immediately. This matters when storing a state means copying a document.

For example, suppose version 1 leads to 2, and 2 has children 3 and 4.
Requests for 3, 4 and 3 again require a snapshot at 2 to start the second
branch. Version 1 can disappear as soon as its change has been applied.
The final lookup returns the saved values in order, including both copies
of the request for 3.

## Building and following paths

For each requested ID, climb until reaching a previously visited ID or the
root. In every new slot, record the child just visited. Zero denotes the
requested end of the path. Save the head of each new path. If the climb
stops at a positive link, negate that link to mark a checkpoint. A request
for an already visited ID does the same, even when the climb took no steps.

Replay the paths in discovery order, following the absolute child links.
Each head starts at a child of the root or of an earlier path. Its parent
was marked on attachment or already ended a path, so the parent's value is
available by induction. Each change then has exactly the parent value that
root replay would supply. Save a state at every nonpositive link, reading
the next child before overwriting the slot. A later branch never needs a
positive slot. No sorting, recursion or separate stack of ancestors is needed.

Let Q count requests, U distinct nonroot targets, H the highest requested
ID and A distinct required nonroot nodes. Each new path ends at a different
target. An additional checkpoint requires at least two needed children.
Every leaf is requested, so there are at most U minus one such forks when
U is positive. At most min(A, 2U − 1) nonroot states are saved for drafts
and drawings. Empty and root-only batches need no paths.

Discovery, scheduling and output cost O(A + Q) expected work, excluding
the state operations. When H exceeds 64Q, a dictionary replaces the dense
slot array. The expected auxiliary metadata cost is O(A + Q) either way.
The cutoff is a heuristic. A dictionary can cost more than an array for
a single target at the end of a long chain.

## What changes in each application

* Drafts use a private byte buffer per multistep path. Fixed-width ASCII
  edits keep offsets valid. Decoding at a checkpoint freezes the current
  text before any later edits. A single step can reuse unchanged text or
  join slices as in `competitor`. For width M and total reached replacement
  length P, the work including setup and output is O(A + Q + P + MU).
  There are at most U buffer initializations and at most 2U − 1 saved texts
  for positive U. Overlapping replacements apply in their original order.
* Drawings carry six integer coefficients and store tuples at checkpoints.
  A diagonal or anti-diagonal parent has only one possible nonzero entry
  per row of its linear part. Composition then takes six products instead
  of twelve. General affine parents use the full formula. Integer sizes
  still affect costs.
* Job completion times fit directly in the slots. Each new path can be
  consumed immediately, replacing links with times for all A needed jobs.
  A forward sweep of H jobs is also allowed when at least half are distinct
  targets or an ordered request list proves that at least a quarter are
  required. For each increasing target, count the target and any parent
  strictly between it and the previous target, starting at zero. These
  gaps are disjoint. The count is a lower bound, so a sweep evaluates at
  most 4A jobs. Finding the bound and checking order cost O(Q) expected
  work. Unordered requests remain valid.

## Comparison and limits

`direct` replays each path. `strong` chooses distinct replay or a prefix
sweep. This implementation shares ancestor discovery with `optimized`
and inlines operations as in `competitor`. Both selective controls retain
each reached state. The rival also sorts reached IDs and may switch to a
sweep based on sampled coverage. Child links replace the sorting step and let
the representation of unobserved intermediate states change.

In the 1,200-edit chain in `check.py`, the last draft is requested twice
along with the root. Both indexed controls save 1,200 nonroot strings of
width 1,024. Here a single buffer and one saved nonroot string suffice.
All 1,200 edits still execute. On the two supplied draft batches the
checkpoint counts are 69 of 129 and 71 of 133 required nodes. These counts
describe saved slots. They give no timings or counts of distinct allocations.

The ordered jobs example requesting every eighth node reaches the sweep
bound exactly. Only each target and its immediate parent are needed.
The sweep executes 1,024 changes for 256 required jobs, while both selective
controls execute 256. Short drafts and batches requesting every version can
also lose because link handling and encoding add work with little reuse.

Outside these examples, a raster editor could preview branches of a mask
history by painting into a private tile buffer and freezing it at forks
and requested frames. This requires pure single-parent updates, a stable
batch and independent snapshots. Merges and externally observable mutations
would require different dependency and ownership rules.

Run `check.py` with Python 3.10 or later, passing `trial.py` and
`competitor.py` in that order. The checks compare all five complete replies
and their nested types, then verify checkpoint sets or the sweep bound.
