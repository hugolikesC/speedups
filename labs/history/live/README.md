# Stream Git checks one commit at a time

A code browser often needs a complete answer before the next edit
exists. The [worker](worker.py) keeps Python and a local Git reader open
and reuses directories and file results from its last snapshot. It
starts empty and stops when standard input closes. The [comparison](RESULTS.md)
includes two live workers, a process that exits after each request and a
batch that sees the whole sequence up front.

The [size and replacement test](churn/README.md) compares the same live
methods on larger changes. Its [timing table](churn/RESULTS.md) includes
the first reply and the cost of the following seven requests.

## Try two requests

Run from this repository with Python 3.10+ and Git. For another repository,
set `repo` to its root. Use a trusted local SHA-1 repository containing
the requested objects. This example submits the same commit twice.

```sh
lab=labs/history/live
repo=.
scratch="$(mktemp -d)"
oid="$(git -C "$repo" rev-parse --verify HEAD)"
printf '%s\n' "$oid" "$oid" | python3 -I -B -S "$lab/worker.py" \
    --repo "$repo" --job structure --stats > "$scratch/replies.jsonl"
python3 -B -c 'import pathlib,sys
a,b = pathlib.Path(sys.argv[1]).read_bytes().splitlines()
assert a == b
print("Both complete replies match")' "$scratch/replies.jsonl"
```

The second answer should report zero file checks and zero new tree
reads. It still checks the commit object and produces all path results.
Use `--job lines` for byte, line and tab counts. With `--plan memory`
the interpreter keeps the same per-file results and asks Git for a fresh
directory listing on each request. The default is `--plan tree`.

### A caller that waits for the reply

Each request is a 40-digit lowercase commit ID and a newline. The worker
flushes one newline-terminated JSON array per request. It can receive an
earlier commit, a repeat, or a different branch. A caller can wait before
choosing what to send next. This example sends the parent only if the
first response contains files and the commit has a parent.

```python
import json
from pathlib import Path
import subprocess
import sys

tool = Path("labs/history/live/worker.py")
cmd = [sys.executable, "-I", "-B", "-S", tool, "--repo", "."]
with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as child:
    def ask(oid):
        child.stdin.write(oid + b"\n")
        child.stdin.flush()
        return json.loads(child.stdout.readline())

    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"]).strip()
        first = ask(commit)
        print(len(first), "paths in HEAD")
        if first:
            ids = subprocess.check_output(
                ["git", "rev-list", "-n", "1", "--parents", "HEAD"]).split()
            if len(ids) > 1:
                print(len(ask(ids[1])), "paths in first parent")
    finally:
        child.stdin.close()
    if child.wait():
        raise RuntimeError("worker failed")
```

Read each reply before submitting another large request. If you redirect
diagnostics to a pipe, drain that pipe too. A missing object, invalid ID
or unexpected worker error ends the stream. With `--stats`, diagnostic
lines on standard error beginning with `live-work ` carry JSON counts.
`git_total` and `requests_total` are cumulative. The other counts concern
the current request. A syntax error inside a file is part of the answer.

## What is reused?

Each array contains pairs of a hex-encoded path and the result of the
[original checks](../incremental.py). Decode names with
`bytes.fromhex(path_hex)`. Sort order is by the raw path bytes. Only
regular files ending in lowercase `.py` are included. All copies of a
file can share one calculation. Cross-file checking needs additional
dependency tracking. Uncommitted working tree changes are invisible.

- The [object reader](pipe/README.md) streams responses from one Git
  process and recomputes object IDs. It obtains the current root from
  the commit itself.
- The [tree cache](trees/README.md) follows directory IDs, retaining just
  those reachable in the latest tree. Every new directory is read once.
  A rename can reuse the same subtree under its new path.
- The worker checks only content IDs missing from the previous result set.
  It requests at most 32 new blob bodies at a time. Each response still
  requires the full path map, sorting, JSON encoding and delivery.
  Empty directories and directories without Python files contribute to
  the tree cache. During a change two generations can coexist.

The worker retains data in memory between requests. If you need to exit
after each request, consider the [restart tool](../restart/README.md).
If all requests are known, compare the [one-shot batch](../restart/once/README.md).
The tree implementation checks SHA-1 object contents on receipt. The
other implementations trust Git's reported IDs. The live comparison
also changes how objects are fetched and directories are enumerated.

## Reproduce

From this project's root, check the committed [data](results.json) and
[tables](tables.py) without Git or network access. Use LF line endings
for the original source digests.

```sh
lab=labs/history/live
python3 -B "$lab/trees/check.py"
python3 -B "$lab/tables.py" --check
python3 -B "$lab/tables.py"
```

The following tests create temporary repositories with Git 2.29+.
They exercise both live methods, repeated and reordered requests,
restored content, raw path bytes and replies before end of input.

```sh
lab=labs/history/live
python3 -B "$lab/pipe/check.py"
python3 -B "$lab/counts/check.py"
python3 -B "$lab/check.py"
```

For the actual histories use CPython 3.13.18, a full checkout of this
project and the three local repositories from the
[release comparison](../restart/transfer/README.md). Set `objects` to
the directory containing `requests`, `flask` and `pytest`. To verify all
four methods once, then collect new timings in a new file, run the
following commands in that shell.

```sh
lab=labs/history/live
scratch="$(mktemp -d)"
python3 -B "$lab/study.py" --replay "$objects" --local .
python3 -B "$lab/study.py" --measure "$objects" --local . --out "$scratch/live.json"
python3 -B "$lab/study.py" --verify "$scratch/live.json"
```

See the [published plan](PLAN.md) for timing boundaries. We
published the inputs and programs before timing. The histories were
already familiar. The [work calculator](counts/README.md) derives
[expected object reads](counts.json) by full enumeration. Every returned
line is checked against full recomputation after timing. The recorded
digests also cover the earlier [published reference](../restart/RESULTS.md)
and the [external histories](../restart/transfer/RESULTS.md). Process
startup and final shutdown count toward totals. Waiting for a person
or for future commits is excluded.
