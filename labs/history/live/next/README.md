# Stream verified Git input with a small working buffer

For a live inventory of regular Python files, a change to how the worker reads a blob can save more memory than time. On the generated one-GiB history, the original tree worker peaked at **149.53 MiB resident**. Counting from a reusable 64 KiB buffer brought the median worker peak down to **20.73 MiB**. Git's child peak stayed near 13 MiB. The full job went from 2.33 to 2.19 seconds in that comparison. These are [separate measurements](limits/RESULTS.md) on a single machine.

## Pick a worker

From a trusted local SHA-1 checkout of this project, submit full commit IDs one at a time. Each worker emits a complete ordered JSON array per line. A repeated ID produces a complete reply and triggers zero new blob checks.

~~~sh
lab=labs/history/live/next
git rev-parse HEAD HEAD | python3 -B "$lab/limits/worker.py" --repo . --job lines --plan chunks --stats
git rev-parse HEAD HEAD | python3 -B "$lab/worker.py" --repo . --job structure --plan stream --stats
~~~

| Worker | Plans | How it gets the answer |
|---|---|---|
| [Original](../worker.py) | memory, tree | Git lists the whole snapshot, or a persistent process reads and validates directory objects and queues up to 32 full blobs |
| [Stream](worker.py) | stream, fused | Validate and process a single full blob at a time. Fused also reuses JSON fragments for unchanged answers |
| [Follow-up](limits/worker.py) | chunks | Count bytes, physical lines and tabs from chunks. Keep the tree plan's directory traversal |
| [Follow-up](limits/worker.py) | delta, combined, cached | Let a persistent Git process report changed paths. Delta uses full blobs, combined counts in chunks, cached reuses JSON fragments for outlines |

Start with **chunks** when a line inventory risks holding many large files at once. The [chunk counter](chunks/README.md) verifies each received blob by recomputing the Git ID over its original header and bytes. The fixed buffer limits input storage. The path map, cached trees, answers, reply and Git process all consume additional space. Outline extraction still needs an entire file for the Python parser.

For outlines use **stream** to process one whole blob at a time. The [reader](stream/README.md) verifies framing and object IDs and discards a blocked connection if a batch is abandoned. The [row cache](rows/README.md) in **fused** stores current serialized values. Both complete replies and the first request matter. Reusing rows helped in some cases and lost in others.

If the project includes huge unrelated directory trees, test **delta** on a copy of the intended workload. It relies on [Git diff behavior](delta/README.md) on POSIX and trusts Git for directory changes. It verifies the commit and blob contents and needs two Git processes. The initial comparison is against the empty tree. Later comparisons use the preceding requested commit, even across branches. Git's internal history and caches are outside the worker's own retention bound. On the directory-heavy case it improved the line run from 268.63 to 159.91 ms. On Requests it worsened 95.31 to 107.75 ms.

## Evidence

The [first comparison](RESULTS.md) uses the [original plan](PLAN.md). The [next comparison](limits/RESULTS.md) tests chunk counts and directory differences on the same inputs under a [second plan](limits/PLAN.md). These experiments are exploratory. There are four reused project windows and three [generated histories](edge/README.md). Eight repeated rounds per case show within-machine variation. A median from one experiment should be compared to its own baseline.

Every timed session includes launch, work counters, complete replies and shutdown. The harness waits for a reply before it sends another request. It checks all replies against independent full evaluation and checks counts against a separate walk. [tracemalloc](space/README.md) and [resident measurements](limits/resident.py) run in separate interpreters outside the performance trial. The resident diagnostic uses [getrusage](https://docs.python.org/3/library/resource.html#resource.getrusage) with a 64 MiB calibration. On this Mac the raw change measured 67,092,480. The probe also accepts a system reporting KiB. The peak of the worker and a child can occur at different times.

## Reproduce

From the project root with Python 3.10+ and Git, run the following checks. The two tables can also be verified offline without the original histories. On systems without POSIX pipes, skip the delta tests and the second live worker.

~~~sh
lab=labs/history/live/next
for file in stream/check.py rows/check.py edge/check.py space/check.py check.py chunks/check.py delta/check.py limits/check.py
do
    python3 -B "$lab/$file"
done
python3 -B "$lab/tables.py" --check
python3 -B "$lab/limits/tables.py" --check
~~~

To rerun on the full inputs, use CPython 3.13.18, a checkout containing the pinned speedups commits and the [three local projects](../../restart/transfer/README.md). Set `objects` to the parent of the requests, flask and pytest repositories. The stress fixtures are generated in a new scratch directory. Several sessions each read a full GiB. Run when the machine is otherwise quiet.

~~~sh
lab=labs/history/live/next
scratch="$(mktemp -d)"
export PYTHONHASHSEED=280173
python3 -B "$lab/inputs.py" "$scratch"
python3 -B "$lab/trials.py" --fixtures "$scratch" --objects "$objects" --measure "$scratch/initial.json"
python3 -B "$lab/trace.py" --repo "$scratch/transfer" --out "$scratch/peaks.json"
for group in catalog large web code self trace
do
    python3 -B "$lab/limits/experiment.py" --measure "$group" --fixtures "$scratch" --objects "$objects" --out "$scratch/$group.json"
done
python3 -B "$lab/limits/resident.py" --repo "$scratch/transfer" --out "$scratch/resident.json"
~~~

The four recording commands each also accept `--verify PATH` alone. A successful replay checks correctness, work and measurement structure. It does not require identical timings.
