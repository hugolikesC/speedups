# Does the preflight help other functions?

We saw the first partial timing results from the [short-span comparison](PLAN.md) before writing this extension. Those programs almost all put two integer arguments in the first two positions of a range. Many programs in the wider project take one count, use a table, or choose their own formula. Charging every function for looking up the range could make the engine slower overall.

Keep [the prototype](early.py) unchanged. Test the seven earlier groups used by [the 168-program comparison](../small-calls/RESULTS.md) plus all 24 main functions from [the later transfer exercise](../plain-sums/transfer/RESULTS.md). Count each main solution once per size and pass, regardless of its method. Leave out specialist checkers and the two groups used to design the preflight. This is a retrospective test on public code. It is not a blind sample.

At nominal sizes 8 and 4,096 compare a direct call, a new 0.43 engine and a new engine with the preflight. Charge for construction and a single answer with imports ready. Exclude input generation, validation and printing. Use the same function and arguments for all three. Keep every decline. The argument seeds are 19,051,187 and 70,481,993 plus the program index. Make nine shuffled blocks per job. Reverse jobs and method order on the second seed. Use CPython 3.13 and 3.15 on the same Mac.

Take a median for each method and program. Report the ratio of total control to trial time over all 192 programs, plus each of the eight groups. Apply the same threshold as in the original comparison. To merit a default on these results the check must beat the release by more than 10% on **all four** eight-unit passes and avoid losing more than 10% of elapsed time on **every** 4,096-unit pass. Flag a single changed answer, mutated input or bypassed shortcut as a failure. Separately count the calls that avoided a source read the released engine would have attempted. Give direct execution times equal prominence.

A pass would support further testing on independently selected programs. No package change or claim about fresh-process startup follows from this follow-up.
