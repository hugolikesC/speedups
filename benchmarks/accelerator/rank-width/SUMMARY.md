# One extra result can make a ranking faster

A request for 1,025 rows finished sooner than a request for 1,024. That happened on the same input with the automatic method in Speedups 0.23.0. Across 18 new examples, its time fell from 14.78 to 10.85 milliseconds on Python 3.13 and from 15.55 to 11.83 on Python 3.15. The request crossed a boundary in the software. Once the limit exceeds a quarter of the input, the package changes the way it builds the list.

The earlier ranking test left a gap. Its 99 applications asked for short lists or every row. A dashboard that displays the first few hundred results fell between those extremes. To see what happens there, we kept the 4,096 records in each application fixed and varied only how many should come back. Every application ran at twelve limits. Eight requests from 65 to 3,072 counted toward the decision. The other four exposed behavior near the ends of the range.

## A different way to spend memory

Suppose you are choosing airport bags for transfer. You sort by destination, then by flight. You need every bag tied at the last eligible destination to choose the right flights. Keeping only the first bags seen there could silently put the wrong one on the list. If two bags have identical keys, their arrival order matters too.

The experimental method, Width, keeps a small set of candidates plus extra ties for requests up to 64 on this input. Above that point it orders all the primary keys. It can use quick passes over integer digits or a stable merge. It looks up the second key only where tied rows could affect the answer. A wide request may need two full arrays of entries. Having that memory available makes the approach possible. Moving the entries still costs time.

## Where it failed

We asked Width to beat the best single alternative by a factor of 1.10 on both Python versions. Each figure sums a median of ten timings for each request. We rotated the five methods so each appeared equally often in every position in the timing sequence. The alternatives included the automatic rule, two direct compiled paths and a complete Python sort. We chose one control for the entire set of eight limits across the 18 applications. The fastest was Getters, with its accessors prepared in advance.

On Python 3.13 the control took 89.47 milliseconds across those cases and Width took 102.10. On Python 3.15 the times were 96.49 and 106.48. The candidate took about 14 and 10 percent longer. It finished ahead on 72 of 144 requests on the first build and 73 on the second. A count of wins alone would have hidden the loss.

The sharpest warning came at 65 results. Width took about 44 percent longer there than at 64 on the first build. The package’s automatic method took almost the same time at both limits. The jump coincided with ordering the whole primary column. Several things change together at the boundary, so those timings cannot isolate the cost of one instruction.

Look at two jobs that both use byte strings. With 2,048 distinct tile addresses, Width beat the fastest fixed alternative for that job by about 1.54 times on both builds. With just seven font table tags, it took almost six times as long as Getters. An address and a tag have the same Python type. Their repetitions and the work needed to resolve ties can be quite different.

## What to try on your own rows

Keep the production data in its usual order. Compare a few real page sizes and the two limits on either side of a method change. Check which original rows come back, including their order inside ties. If the result count can vary, weight the times by how often each request occurs.

The [full tables](RESULTS.md) include a separate repeat on 99 familiar applications with fresh records. The [plan](PLAN.md) fixed the decision before timing. All 140,400 calls returned the expected original objects. The clock included the output tuple and began with records already in memory. These figures describe repeated calls on one Apple Silicon computer.
