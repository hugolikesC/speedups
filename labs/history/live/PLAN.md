# Does keeping Git open help when the next commit is unknown?

An editor gets one revision ID, needs a complete answer and cannot send
its next request yet. The earlier [restart study](../restart/README.md)
measured separate invocations and a batch given all commits in advance.
This study tests whether keeping one Python process and one Git process
open makes the same optimization practical for a live caller.

## Inputs

Reuse the four published 16-commit windows. We already know the results
of the earlier comparisons and the shape of these histories. This is a
matched follow-up on known inputs. The histories, order within each and
reference output digests were frozen before implementing this worker.

1. [Requests](../restart/transfer/requests/revisions.txt)
2. [Flask](../restart/transfer/flask/revisions.txt)
3. [pytest](../restart/transfer/pytest/revisions.txt)
4. [This repository](../restart/revisions.txt)

For each, first run the Python outlines job. Then count bytes, lines
and tabs. Keep every regular Python path, syntax diagnostics, the
raw-byte ordering and the original JSON encoding.

## Comparisons

- **Resume** launches one Python process per revision with the
  [published disk cache](../restart/snapshot.py), starting empty.
- **Memory** keeps Python open, reuses answers by blob ID and requests
  the full listing for each new revision with Git. It launches one Git
  process for the tree and one for any blobs it needs.
- **Tree** keeps both Python and one Git reader open. It asks for the
  commit, reads directory objects missing from the previous tree and
  checks newly required blobs. Both live methods retain answers for
  the latest revision only. Each receives its next ID only after the
  preceding output line has reached the parent.
- **Together** runs the earlier [one-shot batch](../restart/once/README.md).
  It knows all requested IDs at startup. It is a reference for a different
  availability constraint.

The main comparison is memory divided by tree for outlines, per history.
Both workers have identical access to requests and start without saved
state. The additional work retained by tree is directory metadata. Also
report the ratio of resume to tree, the comparison with together, first
reply time, later response times, Git calls, counts and all losses.
These compare complete implementations. In particular, changing how
we obtain Git objects and keeping Git open change together.

## Timing and validation

On the same arm64 Mac use CPython 3.13.18, Git 2.56.0 and local objects.
Each method gets a new instance each round. Exclude one full warmup.
Use two blocks of four balanced orders for eight measured rounds. Each
method occupies each position twice, and each ordered pair of distinct
neighbors occurs twice. Report ratios of median elapsed totals over the
16 requests. Time process startup, every handoff, all output, saved
cache operations where applicable and shutdown. No artificial delays
or operating system cache resets. Parent directory setup, independent
work calculation, data validation and benchmark record writes are
outside the timer.

Compare all returned bytes with full evaluation. Also verify the
published output lengths and digests, including every individual
snapshot, plus independently enumerated work counts. Save every
timing including warmup, source hashes and the exact request order.
Publish the inputs and measured programs before timing. These runs
make no claim about remote repositories, high churn or unrelated
applications.
