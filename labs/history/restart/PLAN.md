# Does file reuse still pay when a job exits between revisions?

The [previous comparison](../SUMMARY.md) knew all 16 revisions at startup.
This experiment models a check triggered by each new commit. It cannot
keep a live interpreter or in-memory results. A second question is how
much the timing changes if a batch really is available in advance.

## Protocol fixed before timing

Take [16 consecutive public commits](revisions.txt) in first-parent order,
ending with [this revision](https://github.com/hugolikesC/speedups/commit/d7d6519bd0535bf259ce69caa5f40f9866b8420a).
These are later than both previously measured windows. Inspect regular
Python files. Use the existing [outline and count functions](../incremental.py)
without changing the question or running the archived programs. Return
every path and every result, in raw path order, serialized to JSON.
Do not discard an inconvenient input or a slow measurement.

Compare three ways to do the work.

- **Fresh** launches one interpreter per revision, lists the tree and
  checks each distinct content ID within that revision once.
- **Resume** also launches once per revision. Save results by content
  ID for just the current revision. Read the previous generation before
  the next snapshot. Include the first cold fill and all reads and writes
  in the total. Use a fresh directory per trial and task.
- **Together** receives all revisions at once. Invoke the earlier
  [three-process Git comparison](../strong/README.md) in one Python
  process with content reuse and batched changes. This comparison assumes
  that the full input sequence can be supplied at the beginning.

The primary result is the ratio of the median total for fresh to the
median total for resume on Python outlines. Repeat for byte, line and tab
counts as a cheap control. Report the individual calls, serialized bytes,
work counts, saved file sizes and comparisons with together. Time Python
startup, Git access, computing results, serializing every answer and
capturing all bytes through process exit. Verification, working directory
creation, cleanup and reference generation are outside the clock.

Use GIL-enabled CPython 3.13 on the same machine as the earlier study.
One complete untimed comparison precedes six timed rounds. Use each of
the six method orders once for each job. No attempt to clear the OS file
cache. Treat these as related measurements, with no inference to the
distribution of jobs in other projects. Verify exact output bytes against
a separate full evaluation of every path and verify the saved call counts
against the sequence of Git blob IDs. Record all clocks and publish the
inputs and programs before collecting timings.
