# One Python process for the whole commit window

`batch(root, commits, job)` calls the existing
[strong control](../../strong/control.py) once with `batch_delta`.
It starts cold and shares checked blobs across the entire window. This
is a comparison for a caller that already knows all requested revisions.
A service asked for one answer before receiving the next revision would
have less information at startup.

Supply a local repository root, a nonempty list of consecutive first-parent
commit IDs in chronological order (full lowercase SHA-1), and either
`lines` or `structure`. The original plan validates the chain, requests
the first tree plus each following change in one batched diff, and checks
each distinct regular `.py` blob once. Git uses two subprocesses plus one
`cat-file --batch` process if blobs are needed. “One process” counts Python
invocations only. Local objects must be available. No checkout, network
access or execution of repository files is required.

The return value is `(snapshots, stats)`. Each snapshot is a fresh list
of `[path.hex(), result]` pairs sorted by raw path bytes. Results follow
[the original checks](../../incremental.py), using lists for tuples.
Syntax diagnostics preserve missing coordinates as JSON null when the
parser supplies them. Snapshots do not share mutable result lists.
`checks` counts evaluated blobs, `payload_bytes` counts their bytes,
`git_calls` counts Git processes and `paths` sums all snapshot sizes.
The original `entries` count includes the initial listing and later patch
records. Sorting, list construction and retaining all snapshots are part
of this call. Interpreter startup and JSON serialization belong to the
outer runner.

Run `python3 -B check.py` from this directory with Python 3.10 or newer.
The tests feed synthetic Git records and payloads to the actual control
without starting Git. Full per-path recomputation checks copies, deletion,
an unchanged tree, a reversion, syntax diagnostics, non-UTF-8 and multiline
names, an empty snapshot, and exact work counts.
