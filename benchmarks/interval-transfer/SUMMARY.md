# When does a time window justify an index?

Two streams of 480 queries reward opposite choices. When a dashboard focuses on a single morning, building a small index on first use takes **1.720 ms**. Wait for evidence of reuse, and it takes **2.169 ms**. Move the windows across four weeks, and the order reverses. Building immediately takes **8.278 ms**. Waiting takes **3.907 ms**.

What if we simply index a region after three eligible requests in a row? That works well on the long burst. It also wastes work when a visitor explores each day briefly and moves on. In 97 queries across 28 such visits, the three-request rule took **6.063 ms**. Answering them with a setup budget per region took **1.584 ms**. Scanning sorted columns still won at **1.516 ms**.

## How it works

The log contains 6,805 synthetic charging sessions. Within each stream, every window is distinct. Each window includes its left edge and excludes its right edge. We need four exact answers. How many sessions overlap the window? How long do they last in total after clipping? How much time has at least one active session? What is the highest simultaneous occupancy?

Sort starts and ends separately. Starts so far minus ends so far gives the active count at any instant. Pairing the columns by sorted position preserves that count everywhere. The overlap count is starts before the right edge minus ends through the left edge. The new pairs preserve that too. They cannot reveal which sessions were present.

Two binary searches isolate the matching ranks. Up to 256 consecutive ranks fit inside two adjacent groups of 256. Each region uses `AdaptiveQuery` to accumulate estimated savings from an index. When those savings cover setup, the planner builds it. Later windows can use that index whenever the omitted pairs all lie outside the window.

In the morning burst, the planner indexed 512 ranks on request 63. Separate medians were 0.994 ms for setup and 1.178 ms for queries and delayed construction. Overall, the planner was **2.07× faster** than building the full index and **1.16× faster** than storing prefix sums and peak data at every start.

## Wide windows and other comparisons

For 64 queries spanning 12 to 22 days each, waiting until request 24 to build a full index took 9.516 ms. The planner built cheaper summaries of 32 ranks each on request three. Preparing those summaries up front was faster still. Both First and Repeat build summaries on their first broad request.

| Workload | Queries | Columns | Full | Summaries | Prefix | First | Repeat | Adaptive |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| One window | 1 | 0.992 | 4.023 | 1.419 | 1.962 | 1.364 | 0.995 | 1.014 |
| Seconds wide | 160 | 1.104 | 4.084 | 1.535 | 2.067 | 6.532 | 1.113 | 1.150 |
| Few wide | 5 | 1.908 | 4.012 | 1.443 | 1.959 | 1.444 | 1.444 | 1.756 |
| Many wide | 64 | 13.096 | 4.116 | 1.750 | 2.063 | 1.777 | 1.758 | 2.197 |
| Morning burst | 480 | 4.425 | 4.495 | 3.106 | 2.508 | 1.720 | 1.844 | 2.169 |
| Roaming | 480 | 3.585 | 4.499 | 3.118 | 2.706 | 8.278 | 3.687 | 3.907 |
| Mixed | 234 | 10.117 | 4.201 | 2.227 | 2.221 | 3.052 | 2.147 | 3.042 |
| Short visits | 97 | 1.516 | 4.107 | 1.749 | 2.114 | 7.760 | 6.063 | 1.584 |

For a single request, filtering raw rows and sorting only matches took just 0.122 ms. The adaptive path spent 1.000 ms on initial setup alone.

## Reproduce

From the repository root, use Python 3.10 or later with the standard library.

~~~sh
python3 -B benchmarks/interval-transfer/check.py
python3 -B benchmarks/interval-transfer/transfer.py
~~~

The table shows median [CPU milliseconds](sample.csv) over five shuffled rounds after one warmup on CPython 3.15.3. Times include fresh construction, routing, delayed indexing and answer creation. Data generation and answer checks run outside the timer.

The estimates come from separate irregular logs. Errors affect when work is done, never which answer is correct. The [method and controls](README.md) explain the tests and limits.