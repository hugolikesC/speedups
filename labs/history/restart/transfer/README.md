# Testing Git scans on three public projects

We used the [same programs](../README.md) on 16 revisions apiece of
Requests, Flask and pytest. See the [plan and release links](PLAN.md),
[measured times](RESULTS.md) and [measurement manifest](manifest.json).
The task was to read the files in these projects and return a Python source
outline or a byte, line and tab count for each path. The projects themselves
were never run. These results describe a code browser or file checker.
They say nothing about how fast a web server can respond to requests or
how long a test suite takes.

## Check the published data offline

Use Python 3.10 or newer. Keep LF line endings in this checkout. The
manifest checks exact source and input bytes, so automatic conversion
to CRLF would change those hashes. Run from this repository's root.

```sh
lab=labs/history/restart/transfer
python3 -B "$lab/tables.py" --check
python3 -B "$lab/tables.py"
```

The [harness](harness.py) stages each set of pinned inputs next to fresh
copies of the [original programs](../sources.json) in a temporary directory.
The measured driver and workers are byte-for-byte identical across projects.
Only the plan, revision lists, inventory and associated digests are different.
The harness runs the original offline recording verifier. The table script
also checks the environment, output lengths, file sizes, launch counts and
warmup exclusion. None of these steps needs Git, a network connection or a
working copy of a third-party project.

## Recompute the outputs

A separate check reads the Git objects and uses the same Python parser
through an [independent traversal](../rebuild.py). Use CPython 3.13.18
for the published output comparisons. If you already have repositories named
`requests`, `flask` and `pytest` with the [pinned revisions](PLAN.md),
set `objects` to their parent, for example `objects="$PWD/objects"`,
and skip the cloning commands. Keep the variable in the same shell. Otherwise,
the following commands download just the history needed for each window
plus a margin. These are bare repositories without a checked-out tree.

```sh
objects="$(mktemp -d)"
git clone --bare --single-branch --depth=32 --branch v2.32.3 \
    https://github.com/psf/requests.git "$objects/requests"
git clone --bare --single-branch --depth=32 --branch 3.0.3 \
    https://github.com/pallets/flask.git "$objects/flask"
git clone --bare --single-branch --depth=32 --branch 8.2.2 \
    https://github.com/pytest-dev/pytest.git "$objects/pytest"
```

Run each command below from the top level of this repository.

```sh
lab=labs/history/restart/transfer
python3 -B "$lab/harness.py" rebuild --objects "$objects"
python3 -B "$lab/harness.py" replay --objects "$objects"
```

Rebuild verifies the published recordings, rehashes each selected Git blob and reconstructs the expected output digests from scratch.
Replay runs the three methods once per job and checks complete answers
against fresh computation with the current Python parser. Both require the
objects in local storage and use no network access.

## Collect new timings

Use CPython 3.13.18 for a comparable recording. Git packing, system load,
filesystem caches and processor speed can change the result. The output
directory must be new. The parent directory should already exist.

```sh
lab=labs/history/restart/transfer
scratch="$(mktemp -d)"
python3 -B "$lab/harness.py" measure --objects "$objects" --records "$scratch/results"
python3 -B "$lab/harness.py" verify --records "$scratch/results"
```

The harness checks that every scan is on the expected first-parent sequence
and performs the expected work. At each invocation it checks every byte
against the full reference. Git work counts include the full tree listing
on each fresh or resumed request. Missing content is streamed in a single
additional Git call when needed. The saved files use the [same local
format](../store/README.md) throughout. Each round begins with empty state.
The worker creates and updates the cache directory on the clock. The driver
creates and removes the parent temporary directory and inspects file sizes
outside the clock. See the [original timing boundary](../PLAN.md).

The three histories include some commits with no changes to selected
Python files. Those requests still have to print every answer and replace
the whole saved snapshot. The separate breakdown for these commits and the calculation of extra
delay per handoff are exploratory. Both were added after counting changes. These short release
windows are related observations from particular projects, so avoid
extrapolating win rates to other projects.
