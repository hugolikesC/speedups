# Chains beat Radix in total and lost 51 of 72 individual jobs

An editor has 4,096 warnings and wants the first one by file name, then by line number. Each line number sits inside a JSON report. After checking the file names, the sorter finds one warning in the earliest file. It can return that warning without opening any report. In this [example](../ties/cases/confirmation/AH.py), sorting on pairs of keys decoded all 4,096 reports.

Two compiled methods and six controls ranked the same rows on one Apple Silicon Mac. At 4,096 rows per job, **Chains** took 48.13 ms in total on CPython 3.13.18 and 51.16 ms on 3.15.3. **Buckets**, the quickest single control on both builds, took 67.95 and 70.48 ms. The ratios of 1.41× and 1.38× cleared the [planned target](PLAN.md) of 1.25× on both builds. Figures below follow that version order.

## Which calls could the sorter skip?

[Chains](buckets/README.md) links the positions of rows sharing a first key in arrival order. It can discard whole groups for short requests. Only tied groups that reach the output need second keys. If the last place falls inside a group, every member can still win that place. Rows tied on both keys keep their original order. Key functions must be safe to skip.

**Pairs** calculated both keys for every row. Across one call for each of the 72 large jobs, it made 294,912 second key calculations. Chains made 153,090. Pairs took 129.93 and 129.90 ms in total. Chains beat Pairs in all 72 large jobs, with total speedups of 2.70× and 2.54×.

Buckets groups rows in Python lists and orders the necessary groups. It evaluated second keys for the same rows as Chains. Chains beat it on 68 and 66 jobs and lost on four and six. The difference between these methods includes the cost of grouping, sorting and building the answer. The study cannot isolate the effect of writing part of the program in C.

## Why the winner depends on the question

[Radix](runs/README.md) can order integers by the bytes that vary. It also handles text and very large integers using comparisons. It beat Chains on 51 of 72 large jobs on each build. Its totals were 48.60 and 51.93 ms, about 1% and 2% longer. On 3.13 the 51 victories saved 4.93 ms. The other 21 jobs cost an extra 5.40 ms. If you run each job once in sequence, a few long delays can outweigh many small savings. Counting wins gives a narrow lead and a wide lead equal weight.

## What went wrong

The largest relative loss to Buckets on both builds came from [cutting cabinet rails](../ties/cases/confirmation/BT.py). Every rail had the same length. Returning the first 409 requests still required cleaning up all 4,096 assembly labels. On 3.15 Chains took 1.70 ms and Buckets took 1.53 ms.

The largest relative loss to any of the six controls came from [road inspections](../ties/cases/confirmation/BG.py). The job needed the first 64 tickets from a list already nearly grouped by district. On 3.15 Chains took 240 microseconds. [DC](../ties/SUMMARY.md), the selected portable method, took 131 microseconds. Both evaluated exactly 109 second keys.

At 64 input rows, Chains beat Buckets on 70 of 72 jobs on each build. Buckets took 0.985 and 1.013 ms in total. Chains took 0.738 and 0.771 ms. Radix had the lowest totals at this size, 0.728 and 0.766 ms.

## What the first call covered

We [chose Chains](choice.json) on 27 development applications before opening the 72 reserved ones. The [results](RESULTS.md) sum each job’s median over 16 rounds, with each method taking each position twice. We checked every result for the original objects in the correct order.

Each observation timed one fresh call on rows in memory, with the modules already loaded. The sorters kept no answers between calls. The interpreter and hardware could warm up. All per-call setup, key functions and the returned tuple counted. We excluded cold process launch, compilation, imports, input creation, checks and disposal of the answer. These synthetic jobs give no universal speed guarantee.
