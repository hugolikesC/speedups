# Release postcard jobs after both proofs clear

A print shop reviews open two-sided postcard jobs before sending the next
batch to press. Several runs can use the same artwork but have different
collection slots. Each refresh shows up to k jobs with the earliest slots.
Smaller job IDs win ties. A job can appear again until the shop commits to
a batch. Each row gives the job ID and the exact front and back versions
to load.

## Inputs and answers

The payload is `((proofs, jobs, k), frames)`. Artwork and job IDs are
zero-based tuple positions. Each proof record gives the current version
and the last approved version. Current versions are positive signed
64-bit integers. Approval ranges from zero, meaning none, through the
current version. Each job specifies the front ID, back ID and a nonnegative
integer collection slot. The jobs and slots stay fixed. Choose k between
one and the job count, inclusive.

Each frame supplies complete replacement records of the form
`(artwork ID, current version, approved version)`, at most once per ID.
Apply the whole frame before selecting jobs. Both sides must match their
own approval. A new revision can put several jobs on hold at once.
The generated shop tracks 72 front and back combinations across 504 to
648 runs. Its desk shows at most 12 jobs per refresh. The local stream
revisits a few designs. Turnover spreads revisions and sign-offs across
the catalogue.

## Two implementations

The ordinary solution sorts job IDs once by slot, updates the released
versions and scans in order until it finds k eligible jobs or runs out.

The integrated solution uses `graph()` to compute each released version
and a shared eligibility flag for each distinct front and back pair.
It builds `rank(initial, k)` over individual jobs after the first refresh.
An eligible job scores the negative of its slot. A held job scores below
every eligible job. Only a changed flag sends replacements for its jobs
to the ranking. Held IDs are filtered out if fewer than k jobs qualify.
The dispatch list always uses current graph outputs because a newly
approved revision can leave the ranking unchanged.

The graph can reuse unchanged proofs while the ranking keeps scores for
unaffected jobs. Construction and grouping take work up front. Comparing
flags still visits the pairs, and a popular back design can change many
scores. The ordinary scan can finish early when many jobs qualify.

Run `python3 -B -S check.py` with the package on `PYTHONPATH`. The checks
include hand calculations, a fresh sort after every edit batch and ties
across the last available place.
