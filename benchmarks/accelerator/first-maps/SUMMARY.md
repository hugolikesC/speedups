# Why the order of a batch can erase a speedup

Imagine a file of raw product descriptions. Half the lines are new and half repeat a small vocabulary. Should a program clean every line from scratch or remember the ones it has already cleaned? Even with exactly the same words and counts, which half arrives first can decide whether a simple accelerator saves any work.

## One call across 99 tasks

We collected 99 new examples of pure calculations on integers, text and bytes. Each author supplied a function for one item and a separate implementation for a whole batch. The general adapter had to use the same single-item function as the direct loop. It could inspect the input but had no earlier jobs, measured costs or stored results. It had to return every answer in the original order. The [plan](PLAN.md) fixed the portable implementation before the new applications were examined.

Each application supplied four seeds, three lengths and four arrangements of values. In 4,752 single calls on CPython 3.13.18 the direct loop took 6.04 seconds in total and the adapter took 4.38. On 3.15.3 the totals were 5.71 and 4.16 seconds. That comes to about 27% less time on each build. Only 1,538 and 1,605 individual batches finished sooner. The [tables](RESULTS.md) make that distinction visible by reporting sums and counts together. A few expensive calculations can matter more to elapsed time than hundreds of short ones.

## Repetition at the beginning or at the end

With 16 copies of every key in shuffled order, the direct loop took 5.33 and 5.11 times as long in total. With all distinct keys, the adapter was slightly slower on both builds. The interesting pair consisted of a repetitive half followed by new values and exactly the same halves in reverse order. Starting with repetition gave ratios of 1.43 and 1.41 against the direct loop. Starting with distinct values left both ratios just below one.

The [frozen adapter](frozen/first.py) takes a bounded sample from the start and asks whether at least a quarter of the positions repeat. If that test fails, the direct loop takes over for the entire tuple. After passing the test, the adapter checks that it can safely reuse values and builds a table in blocks. It never sees the change in the second half of a batch whose initial sample caused it to return directly.

An independent [count of function calls](CALLS.md) confirmed the reason. Across 396 reversed batches of 6,144 items the adapter executed all 2,433,024 conversions. Building a fresh dictionary for the full batch needed 1,292,544. Reversing those same halves back allowed the adapter to match the dictionary's count. Input order alone explained a difference of more than one million conversions. At length 16 the adapter never tried a table. That small-batch rule kept it from paying a full indexing cost. It also meant that 16 copies of a single key still required 16 conversions, however expensive the function.

## The competition matters

Across every job the adapter avoided 35.07% of direct calls. In 481 cases where it skipped work, it still lost on both builds. A lookup, a type check or reconstructing the ordered output can cost more than the computation it replaces. A simple dictionary ran faster overall, taking 3.86 and 3.73 seconds. The application authors' own batch functions took only 1.51 and 1.53 seconds. They could exploit what the transformation meant, including simplifying the computation itself.

These observations came from a shared arm64 Mac. They start after imports and input creation and include all decisions and the complete return. No timing includes the independent answer check. All applications qualified on both interpreters. The [guide](README.md) gives commands to check the recordings or replay each call. The results suggest testing a method that can notice repetition later in the tuple. They also give a reason to keep an existing function in the comparison, especially when processing mostly distinct data or short batches.
