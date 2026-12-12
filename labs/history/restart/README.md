# Reuse Python file checks across Git revisions

Use [snapshot.py](snapshot.py) to scan a committed tree and keep the
result of each pure file check until the next invocation. The process
can exit between commits. A copy or rename can share an existing result.
The [measurements](RESULTS.md) cover both individual requests and the
case where the entire sequence is available together.

A [follow-up comparison](transfer/README.md) applies the same scans to
the release histories of Requests, Flask and pytest.

## Run on your own checkout

Run from the top level of this project with Python 3.10+ and a recent
Git. Set `repo` to the root of a trusted local checkout. Keep the
cache in a dedicated directory with a single writer. These commands
request the same snapshot twice and compare the entire output.

```sh
tool=labs/history/restart
repo=.
scratch="$(mktemp -d)"
python3 -I -B -S "$tool/snapshot.py" --repo "$repo" --job structure \
    --cache "$scratch/cache" --stats HEAD > "$scratch/first.jsonl"
python3 -I -B -S "$tool/snapshot.py" --repo "$repo" --job structure \
    --cache "$scratch/cache" --stats HEAD > "$scratch/second.jsonl"
cmp "$scratch/first.jsonl" "$scratch/second.jsonl"
```

For an unchanged commit, the second invocation should report zero
checks on standard error. Reuse the cache path for the next commit.
Omit `--cache` for a fresh run. You can supply a full lowercase object
ID instead of HEAD. Local uncommitted edits are ignored. Every object
must be available locally. The worker reads source bytes from Git and
parses them without checking out or importing any archived code.

The output is one JSON array per revision, with one pair per regular
`.py` path, sorted by raw path bytes. Decode the first value with
`bytes.fromhex(path_hex)`. The second value depends on the job.

- `structure` produces `["ok", statement_count, definitions]`, where
  each top-level definition has a kind, name and line. A syntax error
  yields `["syntax", message, line, offset]` with missing positions
  represented as JSON null. Parser versions can affect results.
- `lines` produces `[bytes, physical_lines, tabs]`, counting a final
  unterminated line. This check treats the input as bytes.

Results depend on content alone under the chosen checker and interpreter.
Blob IDs must refer to immutable, trusted bytes. The [store](store/README.md)
keeps just the last snapshot. The worker uses the job, source hashes,
interpreter and parser settings to decide whether to reuse it. Switching
jobs in one folder replaces the previous generation. Allocate separate
directories to keep both. Checks that read imports, paths, environment
variables or other mutable state require more information in the key.
Failures propagate. Use a fresh directory if a saved result is damaged.

## Replay the experiment

The [protocol](PLAN.md) and [programs](sources.json) were published
before measurement. The two commands below require the original Git
objects. Use a full clone containing the [16 listed commits](revisions.txt).
The together mode requires consecutive first-parent commits, oldest
first, with full SHA-1 IDs. It holds all answers in memory.

```sh
tool=labs/history/restart
scratch="$(mktemp -d)"
python3 -I -B -S "$tool/snapshot.py" --repo . --job structure --stats \
    --together $(cat "$tool/revisions.txt") > "$scratch/all.jsonl"
python3 -B "$tool/trial.py" --replay .
```

The [trial](trial.py) computes a [full reference](oracle/README.md)
for every requested path. It compares every worker's complete bytes
against this reference, verifies counts against the [Git inventory](inventory.json)
and checks the ordered first-parent sequence. The [batch wrapper](once/README.md)
uses three Git invocations on this history. Replaying once exercises both
jobs and all three methods without overwriting the published observations.
For new timing data, run the following command with the same Python build
used in the [tables](RESULTS.md) for the closest comparison.

```sh
python3 -B "$tool/trial.py" --measure . --out "$scratch/local.json"
python3 -B "$tool/trial.py" --verify "$scratch/local.json"
```

Process startup, serialized output through exit, Git launches and cache
reads and writes are on the clock. The initial warmup is recorded and
excluded. Verification and temporary directory creation and cleanup are
outside the clock. The operating system may keep files in memory.
The totals describe repeated local scans. They exclude CI scheduling,
cloning, external cache transfer and machine provisioning.

For an independent check, run `python3 -B "$tool/rebuild.py" .` under
CPython 3.13.18. It traverses the original commits, rehashes each
Git blob and recreates the per-revision and joined output digests
using a separate reader and checker. Both checks rely on the same
Git executable and Python parser.

## Check without the measured Git history

```sh
tool=labs/history/restart
python3 -B "$tool/once/check.py"
python3 -B "$tool/store/check.py"
python3 -B "$tool/check.py"
python3 -B "$tool/report.py" --check
python3 -B "$tool/report.py"
```

Only `check.py` at the root of this lab needs Git 2.29+ in this set
of commands. It uses a temporary bare repository. The report checks
the [saved measurements](results.json) and tests rejection of altered
records. It can validate internal consistency offline. It cannot
independently prove that a recorded duration came from a particular clock.
