# Does one application drive the aggregate?

See the [results](RESULTS.md). From this directory, run the following with Python 3.10 or newer.

```sh
python3 check.py
python3 sensitivity.py
```

The second command reads the twelve `apps-K-tag-seed.json` recordings in
the parent directory. An optional directory argument selects another saved
series. The script prints a Markdown table and uses only the standard
library. It never runs the applications, loads the extensions or records
new timings. The tests use synthetic clocks, including an application large
enough to change which method wins overall, shuffled case order, mixed
results across seeds, and exact ties.

Each row fixes a CPython version, cache capacity and native method. For
each of the twelve named applications and each seed, take the median of
the recorded nanoseconds separately for LRU and the method. Divide the
sum of the 24 LRU medians by the corresponding sum for the method. A
ratio above one favors the native method. A both-seed win requires a
strictly lower median than LRU on **each** seed for that application.

Drop one named application at a time, removing both seeds from both
totals. The low and high columns give the smallest and largest of the
twelve resulting ratios, each based on 22 observations. The parentheses
identify the omitted application, choosing the first alphabetically on
an exact tie. All comparisons use integers and exact fractions before
display rounding.

The table describes sensitivity to these particular applications. Larger
jobs carry more weight, the two seeds can be correlated, and these ranges
are not confidence intervals. Source and transfer workloads, compilation
and loading are outside this comparison. The script requires both native
methods and the pinned versions, seeds, capacities and names. Use the
[parent report](../report.py) for the full recording and eligibility
checks before interpreting the table.
