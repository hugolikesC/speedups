# Independent workload tests

A different contributor tried each of these techniques on additional inputs, including cases where the original shortcut could be slower or incorrect. These are internal cross-checks on generated workloads. They share the project and local hardware. They do not establish outside replication or a speedup on arbitrary input.

Run the available challenges from the repository root. You can give a space-separated list of lab names to select a subset.

~~~sh
python3 -B tools/labs.py challenge --portable
python3 -B tools/labs.py challenge documents records
~~~

The [catalog](README.md) lists native dependencies. Omit `--portable` to include native-only labs. A passing script checks the outputs and runs the experiment. The ranking can change across machines and runs. Open the write-up to see which methods include setup, and whether the metric is measured time, simulated time, bytes, or work avoided.

| Workload | Second experiment | Reproduce |
|---|---|---|
| [arithmetic](arithmetic/README.md) | [Faster tolerance checks for a reused fixed-point coefficient](arithmetic/CHALLENGE.md) | [Source](arithmetic/challenge.py) |
| [bulk](bulk/README.md) | [When fewer weight masks make filtering faster](bulk/CHALLENGE.md) | [Source](bulk/challenge.py) |
| [cascade](cascade/README.md) | [When does a second range justify another index?](cascade/CHALLENGE.md) | [Source](cascade/challenge.py) |
| [concurrency](concurrency/README.md) | [Skip repeated scans when a byte budget is nearly exhausted](concurrency/CHALLENGE.md) | [Source](concurrency/challenge.py) |
| [delta](delta/README.md) | [When can a log encoder skip yesterday’s comparisons?](delta/CHALLENGE.md) | [Source](delta/challenge.py) |
| [dependencies](dependencies/README.md) | [When should a planner remove unused branches?](dependencies/CHALLENGE.md) | [Source](dependencies/challenge.py) |
| [documents](documents/README.md) | [One saved position speeds up local typing](documents/CHALLENGE.md) | [Source](documents/challenge.py) |
| [evaluation](evaluation/README.md) | [When can a table beat binary search?](evaluation/CHALLENGE.md) | [Source](evaluation/challenge.py) |
| [grammar](grammar/README.md) | [Two shortcuts for overlapping dictionary counts](grammar/CHALLENGE.md) | [Source](grammar/challenge.py) |
| [records](records/README.md) | [Search a whole batch for a rare field](records/CHALLENGE.md) | [Source](records/challenge.py) |
| [replay](replay/README.md) | [How much of a week should one correction invalidate?](replay/CHALLENGE.md) | [Source](replay/challenge.py) |
| [retrieval](retrieval/README.md) | [When do exact BM25 score masks help?](retrieval/CHALLENGE.md) | [Source](retrieval/challenge.py) |
| [scheduling](scheduling/README.md) | [When a dispatch queue can skip the event engine](scheduling/CHALLENGE.md) | [Source](scheduling/challenge.py) |
| [streaming](streaming/README.md) | [Why one extra byte slowed a line reader](streaming/CHALLENGE.md) | [Source](streaming/challenge.py) |
| [structured](structured/README.md) | [Which repeating column should drive a grouped sum?](structured/CHALLENGE.md) | [Source](structured/challenge.py) |
| [tape](tape/README.md) | [When does the tape engine save time?](tape/CHALLENGE.md) | [Source](tape/challenge.py) |
| [tools](tools/README.md) | [Can a recurring workflow skip repeated argument work?](tools/CHALLENGE.md) | [Source](tools/challenge.py) |
| [validation](validation/README.md) | [What if small edits accumulate?](validation/CHALLENGE.md) | [Source](validation/challenge.py) |
| [vectors](vectors/README.md) | [Exact overlap search by column](vectors/CHALLENGE.md) | [Source](vectors/challenge.py) |
