# Python allocation peaks during live Git requests

`measure(repo, revs, plan)` runs one fresh worker on eight full lowercase
SHA-1 commit IDs from a trusted local repository. It always selects
`--job lines --stats`. Plans `memory` and `tree` use the
[original worker](../../worker.py). Plans `stream` and `fused` use the
[next worker](../worker.py). Python 3.10+ and Git are required.

For example, from this directory, point `repo` at a local repository
with at least eight first-parent commits.

```python
from pathlib import Path
import json
import subprocess
from memory import measure

repo = Path("/path/to/local/repository")
revs = subprocess.check_output(
    ["git", "-C", repo, "rev-list", "--first-parent", "--reverse", "-n", "8", "HEAD"],
    text=True,
).splitlines()
result = measure(repo, revs, "tree")
print(json.dumps(result, indent=2))
```

## What the peak covers

Each call launches a separate Python process with `-I -B -S`. A short
wrapper uses `runpy.run_path` to load the chosen program, sets the same
arguments as a direct invocation and calls its `main()`. The wrapper
interposes one generator on the binary input iterator. The first time
the worker requests a line, that generator calls `tracemalloc.start(1)`
immediately before reading from the real binary input. No request has
been processed or used for warmup.

This boundary excludes initial imports, argument parsing, plan selection
and initial connection setup. Both workers finish their plan-specific
imports before they iterate the requests. An import made later, in
response to a request, would count. Tracing includes processing, cache
updates, building and sending replies and work counts, and worker cleanup
through the return of `main()`. The wrapper then samples the current and
peak counts once, stops tracing and writes a separate diagnostic.

The parent sends one commit ID and waits for a complete LF-terminated
JSON reply before sending the next. It parses, counts and hashes the
returned bytes outside the traced process. The parent collects standard
error in a temporary file to avoid blocking the worker. It requires eight
work reports, one memory diagnostic, no extra output and a successful
exit. A failed session does not produce a measurement.

## Reading the returned dictionary

* `plan` names the selected worker method.
* `peak_bytes` is the high-water mark of traced Python allocations during
  the whole session. `final_bytes` is the current count just after the
  worker returns. This can include interpreter caches.
* `snapshots` contains eight pairs of byte length and SHA-256 for exact
  replies, including the terminating LF. `all` is the corresponding pair
  for their concatenation. Compare both with an independent reference.
* `work` contains the eight worker count dictionaries in request order.

These numbers do not measure resident memory, all native allocations,
Git child processes, kernel pipes, filesystem caches, the parent's reply
storage or allocations made before tracing began. A lower peak need not
mean that the whole application uses proportionally less RAM. Tracing
also changes execution costs. Keep these sessions separate from timings.

Run `python3 -B check.py` here to check both original plans on disposable
small histories, including repeated content, renamed paths and an empty
tree. The checks independently derive expected replies and object counts,
and reject invalid input, failed sessions and inconsistent diagnostics.
