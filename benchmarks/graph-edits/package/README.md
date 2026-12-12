# Replay the graph study through the package

Run from the repository root with Python 3.10 or newer. The check uses
the local `speedups` package, standard library and published study files.

```sh
PYTHONHASHSEED=280173 python3 -B -bb benchmarks/graph-edits/package/check.py
```

The script regenerates all 10 development and 24 test streams. It checks
the published source and record digests, then verifies the input and answer
fingerprints against the development recording and both test recordings.
For every stream, [the oracle](../H/audit.py) recomputes the whole graph
after every edit.

`EditGraph` receives the original integer plan. The `Graph` replay creates
one input handle per source, declares each callback on the corresponding
handles and verifies the resulting plan before calling `compile`. Every edit
uses the original input handles. Both replays keep all answers until the
runner is released, then compare every tuple by type, contents and order.

A small parcel example uses an unhashable callable to round weight up to
the next 100 g band. The weight itself is also an output. Moving from
101 g to 199 g changes that output while leaving the charge unchanged.
Moving to 201 g changes the band and the charge.

The separate counted passes use the [study wrappers](../compare.py).
On CPython 3.10.22, 3.13.18 and 3.15.3 each interface returned 768
development and 2,008 test answers. The observed callback counts agreed
with F on every stream, totaling 168,892 and 587,185 respectively.
The charge callback ran zero times for the first weight change and once
for the second. Future schedules may change those counts. Differences in
call counts are reported separately from answer failures. This check
collects no timings.
