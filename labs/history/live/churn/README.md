# How much input can a live worker afford to reread?

The [four project histories](../RESULTS.md) usually changed very little
between requests. This follow-up starts with a cold scan of 32 files
and replaces one or all 32 on each of seven subsequent requests.
It uses the two unchanged [live implementations](../worker.py). See the [preselected comparison](PLAN.md),
[results](RESULTS.md) and [all recorded clocks](results.json).

## Rebuild the report offline

From the repository root with Python 3.10+ and LF line endings, run the
following commands. No Git executable or source history is needed here.

```sh
lab=labs/history/live/churn
python3 -B "$lab/measure.py" --verify "$lab/results.json"
python3 -B "$lab/tables.py" --check
python3 -B "$lab/tables.py"
```

The [measurement code](measure.py) checks the [file hashes](sources.json),
the order of methods, the warmup and every timed observation. It verifies
the digest of each sequence of replies against the [input record](inputs.json).
The [report code](tables.py) separately derives the expected replies from
the filenames, edit indices and file sizes, without using Git or parsing
any of the generated programs. It checks every output digest. This
protects against a changed file returning the old answer by mistake.

## Generate the histories and exercise both workers

Use a recent Git with SHA-1 repositories and fast-import support. The
[generator](fixtures/README.md) makes disposable bare repositories. No
network access, working tree or earlier history is needed.

```sh
lab=labs/history/live/churn
python3 -B "$lab/fixtures/check.py"
python3 -B "$lab/expected/check.py"
python3 -B "$lab/measure.py" --replay
```

The first two tests use small temporary files. Replay generates all six
histories and runs each method on each job once. A [second reader](expected/README.md)
reads every path in every snapshot and checks object IDs, directory
entries, the number of replacements and the actual Python results.
The largest case streams 256 MiB of uncompressed Python source to Git.
The repeated comments compress very well. A complete replay processes
several times that many bytes.

To collect another recording use a new file. The [published run](results.json)
used CPython 3.13.18 and Git 2.56.0 on arm64 macOS.

```sh
lab=labs/history/live/churn
scratch="$(mktemp -d)"
python3 -B "$lab/measure.py" --inventory > "$scratch/inputs.json"
cmp "$scratch/inputs.json" "$lab/inputs.json"
python3 -B "$lab/measure.py" --measure "$scratch/times.json"
python3 -B "$lab/measure.py" --verify "$scratch/times.json"
```

## What the two methods pay for

Both workers start cold, keep the previous revision's file results and
read precisely the same file contents. Both return a full answer before
the [caller](../exchange.py) supplies the next commit. Each round times
startup, all eight replies and final process shutdown.

The memory method lists the tree for every request. Each request also
needs some file contents, so it launches a second Git process. It trusts
Git's reported object IDs and consumes blob bodies individually. The tree
method uses one Git process, reuses directory IDs and recomputes object
IDs as it receives the bytes. It can hold 32 blob bodies at once, up to
32 MiB here, before analyzing them. The Git reader and Python checker
can overlap differently. The times measure these complete choices.

The fixture uses large blocks of the same byte. It compresses well.
The number of declarations stays fixed as the source grows. The length
of each reply stays fixed within any one job in a given history.
The variable here is the amount of uncompressed source each worker has
to accept and examine. Changing the content, object packing
or hardware could shift the results.
