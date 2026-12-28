# Checking ordered reductions with a packing line

A picker processes whole lots in order. State is the number of units in the open carton. An exact fit dispatches a full carton. A lot that would overflow the carton dispatches the old carton and starts a new one with that lot. In the fixtures, each lot is smaller than capacity except for unit lots with capacity one. A step takes its handling cost plus the absolute station index. Repeating a station keeps that index.

The contribution records elapsed work, number of dispatches, sum of dispatch times, and first and last dispatch labels. Each label includes the station, packed quantity and a Boolean full flag. Joining two spans shifts every dispatch in the right span by the duration of the left. Reordering spans can therefore change the result. Both lots and contributions are immutable, unhashable objects that reject comparisons.

## Oracle and cases

The oracle tracks the free space and records each dispatch individually. For very large runs it uses a closed form for one particular packing sequence. With capacity 31, initial fill 3 and lot size 4, step 7 fills a carton exactly. Partial cartons containing 28 units depart at steps 15, 22, 29 and so on. Their dispatch times follow an arithmetic progression.

* A routine shift alternates edits, regular window queries, spot checks, station repeats and clears.
* An unaligned window ends in a one-item block. Replacements change the state entering untouched neighbors, cross the dense repair threshold, and leave work pending across empty queries. Short paths and a rotated cycle precede large repeats. A duplicate edit then changes the repeated station.
* Unit cartons force a single state. Growing and shrinking both endpoints around a common midpoint challenges the order of left extensions, checkpoint thinning and exact reply retirement.
* Many starting fills request 96 steps of a 128-state cycle. Distinct partial paths cross the repetition budget before a previous request returns.

Run `python3 -B audit.py path/to/interval.py path/to/candidate.py` with the two reviewed Python modules. The script checks both engines against the oracle, checks exact nested types including Boolean flags, and revisits all saved replies after releasing the engines.

Both engines matched the oracle for all 1,351 operations per engine. The replay included 1,136 queries, 163 repetitions, 48 edit batches and four clears. All 1,299 saved replies per engine retained their original values and types.

Coverage is finite. Partial paths can store separate prefixes even when their one-step transitions are shared. Retirement may then discard useful state. The audit does not determine performance or cover every possible callback or cache history.
