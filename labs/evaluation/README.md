# Fast, exact scores for changing tables

This directory contains four independent Python modules. They operate on ordinary local data, such as inventory labels, inspection results and product titles. They require Python 3.10 or newer and the standard library. No installation or network access is needed.

| Task | Start here | Reused work |
|---|---|---|
| Count agreements between one column and many others over overlapping groups | [PackedScores](bitplanes.py) | One comparison bit per row per column |
| Recalculate agreement and macro-F1 after corrections | [IncrementalScores](incremental.py) | Per-label counts and the exact sum of F1 terms |
| Maintain tied AUROC, the best reward threshold and top-k counts | [RankTable](ranks.py) | A binary tree over fixed ranks |
| Compare text to one or many acceptable spellings | [TextScorer](textscore.py) | Shared token counts, a reference index and bounded caches |

[The measured result](SUMMARY.md) compares repeated searches for the best threshold against direct scans, a sorted search over all queries and binary search on precomputed hull edges.

## Try the six example records

Run these commands from this directory. [example.csv](example.csv) is synthetic.

~~~sh
python3 -B check.py
python3 -B bench.py --quick
python3 -B score.py packed example.csv family reviewed source --group north
python3 -B score.py pairs example.csv family reviewed
python3 -B score.py ranks example.csv priority positive --bins 6 --top 3
python3 -B score.py text example.csv item key alias
~~~

The `reviewed` column agrees on three of six rows and three of four northern rows. The overall macro-F1 is `47/90`. The priority ordering has AUROC `3/8`. Among the titles, normalized exact match averages `2/3` and multiset F1 averages `53/60`.

[score.py](score.py) reads a UTF-8 CSV with distinct nonempty column names and emits one JSON object. A filename of `-` reads standard input. Rates are reduced rational strings, counts are integers, and undefined rank metrics are `null`. Input labels are strings, including empty strings. An empty text alias is a valid empty reference. Flags must be `0` or `1`. Pass `--group` repeatedly to select overlapping groups. `packed` and `text` process chunks, with `--batch 16384` by default. Chunks do not affect the answers. `pairs` retains the rows to support `--replace edits.csv`. That file needs a zero-based `row_id` column and both named label columns. Each row replaces the values at that ID. `ranks` processes rows in one pass and retains only the counts and tree. For repeated queries use the library interfaces in one process.

## Count many overlapping groups

~~~python
from bitplanes import PackedScores

p = PackedScores(b"\x00\x01\x02\x00", {
    "east": b"\x00\x01\x01\x00",
    "west": b"\x01\x01\x02\x00",
}, choices=3)
early = p.mask([1, 1, 1, 0])
both = early & p.agreement_mask("east")
assert p.counts(both)["west"] == (1, 2)
assert p.report({"early": early, "all": None})["all"]["east"] == (3, 4)
~~~

Use codes in `range(choices)`, or pass a sequence of distinct hashable labels as `choices`. All columns must be the same length. One result is the integer pair `(agreements, selected rows)`. An empty selection gives `(0, 0)`. Row zero is the low bit. Compose masks with `&` and `|`, and use `p.all_mask ^ subset` for the complement. A mask is valid only for its original row order.

For one unfiltered count, `agreement_counts(reference, columns, choices=...)` uses one-hot bytes for up to eight categories. Bitwise AND leaves a single set bit precisely where the labels agree. For repeated groups with at most 256 categories, interleaved byte lanes let the interpreter's native integer operations compare many rows together. Larger alphabets use general equality. Counting a group takes one integer intersection and a population count per column. The packed data occupy one bit per row per column plus object overhead. Building the index reads every column. Reuse pays off when many group counts are needed. If very small groups are already available as lists of row IDs, indexing those rows directly can be faster. Mask cost depends on the highest selected bit.

## Correct paired labels

~~~python
from fractions import Fraction
from incremental import IncrementalScores

s = IncrementalScores.from_columns(["red", "blue"], ["red", "red"])
assert s.scores() == (Fraction(1, 2), Fraction(1, 3))
s.batch_update([(1, "blue", "green"), (1, "blue", "blue")])
assert s.scores() == (1, 1)
new_id = s.append("green", "red")
s.update(new_id, "green", "green")
s.remove(new_id)
~~~

Agreement is the proportion of equal pairs. For each label let `h` count matching pairs and `t` count all appearances in both columns. Macro-F1 is the mean of `2h/t` over labels present on either side. Both values are exact `Fraction` objects, defined here as zero on an empty table. An edit touches at most four labels. Removing their old terms and adding their new terms suffices. Equal denominators are grouped, and a query folds only the net changes. A large least common multiple can still make exact arithmetic expensive.

Row IDs are stable and never recycled. A batch validates its entire input before applying the last replacement for each ID. Labels must have stable hashing and equality. Python treats `True` and `1` as the same label. Use a sentinel for missing data. The index stores snapshots of the original columns, live additions and deletion markers.

## Rank an inspection queue

~~~python
from ranks import RankTable

r = RankTable(8, [(6, True), (6, False), (4, True), (1, False)])
assert r.top(1) == (6, 1, 1)  # include both rows tied at rank 6
assert r.report().threshold == 4
r.replace((6, False), (2, False))
assert r.report().auc == 1
assert r.at(4) == (2, 0)
r.adjust([(4, True, -1), (7, True, 5)])  # signed counts
~~~

Scores are plain integers from zero through `bins - 1`. Higher scores have priority. The second field is a Boolean outcome. For an arbitrary fixed ordered domain, encode each distinct value by its rank in the sorted domain. This preserves ordering and ties without rounding. Adding a new rank between existing ranks requires a new encoding.

The chosen threshold accepts all scores at or above the threshold and maximizes `reward * accepted_positive - penalty * accepted_negative`. Defaults are one for both weights. A tie favors more accepted rows, then the highest threshold giving that set. The threshold `bins` rejects everything. `top(k)` includes all ties at the k-th score. `adjust` checks the net change per bin and rejects underflow. The caller tracks row identity. The table cannot tell two observations with identical score and outcome apart.

The AUROC numerator counts each positive above a negative twice and each tied pair once. Divide by twice the product of class counts. It is undefined when either class is absent. In the tree, each leaf contributes the product of its two counts for ties. A parent adds the children's numerators and twice the number of positives on the higher side times negatives on the lower side. A best prefix either lies in the higher side or contains all of that side followed by a best prefix of the lower side. These two identities suffice to rebuild only the paths above changed bins.

With `B` bins, construction takes `O(rows + B)` time and `O(B)` storage. A replacement, threshold lookup or top-k query takes `O(log B)`. The root report takes constant many integer operations. Exact fraction reduction depends on operand size. Use a compact rank domain to keep memory proportional to useful bins.

## Choose thresholds for many cost settings

~~~python
from fractions import Fraction
from ranks import Frontier

fixed = Frontier.from_rows(4, [(3, True)] + [(1, True)] * 3 + [(1, False)])
assert fixed.best(reward=1, penalty=4).threshold == 3
assert fixed.best(reward=1, penalty=3).threshold == 1
assert [s.threshold for s in fixed.best_many([(1, 4), (1, 3)])] == [3, 1]
choice, value = fixed.best_f(beta_squared=Fraction(1, 12))
assert (choice.threshold, value) == (1, Fraction(13, 16))
~~~

Call `table.frontier()` to take the same kind of frozen snapshot of a live `RankTable`. A snapshot is independent of later edits. Direct construction takes `O(rows + B)` time. The snapshot from a table takes `O(B)` time. Both retain `O(H)` vertices and search data, with `H ≤ B + 1`. Each query takes `O(log(H + 1))` integer comparisons, plus integer arithmetic and any final fraction reduction. Use an exact `Fraction` for a noninteger value of beta squared. With no positives, F-beta is defined here as zero for every cut.

For each occupied score, plot cumulative accepted negatives `N` and positives `P` in descending score order. Begin with the reject-all point. Keep the upper convex hull, deleting the middle of any three adjacent points whose slopes fail to decrease strictly. No score tie is split. Along the hull the ratio `x/y` increases, where `x` and `y` are the next increments in `N` and `P`. A reward `r` and positive penalty `p` justify advancing exactly while `r/p ≥ x/y`. Zero penalty accepts all rows.

For `b = beta² > 0` and `T` total positives, maximize `(1+b)P / (bT+P+N)`. When `T > 0` maximizing this is equivalent to maximizing `P / (bT+N)`. Advancing improves or ties precisely when `bT ≥ (Px−Ny)/y`. A deleted point cannot improve either objective because it lies on or below the segment connecting its neighbors. A tie favors the later vertex. Consecutive F breakpoints increase because their difference at a shared vertex is its positive count times the increase in `x/y`. A horizontal last edge has `y=0` and is skipped for both searches except the explicit zero-penalty or zero-positive cases.

The positive rises on the completed hull have maximum `M`. Distinct breakpoints have denominators at most `M`, so they differ by at least `1/M²`. The floors after scaling by `M²` therefore form a strictly increasing integer array. Binary search finds all definite advances. If the query shares a floor with an edge, one exact cross product resolves that edge. For query denominators at most `M`, equal floors already force equality. The general test remains exact for arbitrarily large query denominators. `best_many` uses this shortcut and preserves input order.

## Compare titles and tags

~~~python
from textscore import TextScorer

catalog = TextScorer([["Blue Lake", "Lake Blue"], "oak oak elm"])
assert catalog.evaluate([" BLUE lake ", "elm oak"]) == {
    "exact_match": "0.500000", "f1": "0.900000"
}
~~~

Normalization applies Unicode NFC, case folding, NFC again, and whitespace splitting. It preserves punctuation and repeated words. Exact match requires the same token sequence. Multiset F1 is twice the sum of minimum token counts divided by the combined token count. Empty against empty scores one, and empty against nonempty scores zero. Each metric uses the best of the accepted references. `score_many` returns exact per-item pairs. `mean` gives exact means, and `evaluate` rounds once with ties to even. Pin the Unicode database version for comparisons across runtimes.

Identical normalized references share storage. Large reference sets have a token index so a candidate only visits references sharing a token. The parsed-string and pair caches each retain at most `cache_size` entries, independent of compiled reference storage. Small catalogs share a first-in-first-out budget across per-key dictionaries. Larger catalogs use a single least-recently-used pair cache. A small vocabulary and repeated comparisons are favorable. With high diversity, cache handling can dominate. Set `cache_size=0` to disable memoization.

## Verify and benchmark

~~~sh
python3 -B check.py -v
python3 -B bench.py --rows 65536 --bins 4096 --groups 12 --edits 32 --repeat 5
python3 -B bench.py --only ranks --json
~~~

[check.py](check.py) runs examples, randomized and exhaustive comparisons to direct definitions, invalid-input tests, cross-module agreement, the CSV fixture and miniature versions of each benchmark. The scalar checks include tied and empty groups, atomic batches, very large counts, short token multisets and Unicode edge cases.

[bench.py](bench.py) generates inputs from seed 867 by default. Each method runs an untimed correctness pass. Measured samples alternate which implementation runs first. Every timed answer, including each intermediate correction, is checked for equality outside the timer. Output reports the ratio of median reference time to median indexed time. A ratio below one means the reference won. `--json` includes all wall and process CPU samples in nanoseconds, with reference samples first. `--edits` also sets the number of cost or F-beta settings in each grid. `--classes` sets the paired-column alphabet size. Throughput counts actual pairs, group-by-column counts, rows, completed threshold choices or edits with a report after each edit. Fixture generation, CSV parsing and JSON formatting are outside the benchmark.

| Case | Reference work | Indexed work |
|---|---|---|
| `packed.one_pass` | `sum(map(eq, ...))` over four byte columns | Translate to one-hot bytes and count matches |
| `packed.vs_xor` | XOR the byte columns and count zero bytes | Translate to one-hot bytes and count matches |
| `packed.group_cold` | Construct one active bit per byte and count intersections | Construct one bit per row, including group masks, then count |
| `packed.group_reuse` | Filter precomputed bytes with `itertools.compress` | Intersect existing masks |
| `packed.vs_byte_lanes` | Intersect existing one-bit-per-byte masks | Intersect existing one-bit-per-row masks |
| `pairs.one_pass` | `Counter` over both columns, exact class sum | Construct and query the mutable index |
| `pairs.vs_recount` | Repeat the full count after each change | Update affected classes and report |
| `pairs.vs_delta_counts` | Maintain label counts and rescan classes using a common denominator | Maintain the exact sum as well |
| `ranks.one_pass` | Build and scan a flat histogram | Build the tree and report |
| `ranks.vs_histogram` | Update the histogram and rescan its bins | Repair two paths and report |
| `ranks.vs_blocks` | Maintain square-root-sized blocks and scan block summaries | Repair two paths and report |
| `ranks.grid_setup` | Build cumulative counts at occupied cuts | Build the hull and both breakpoint arrays |
| `ranks.grid_cold` | Construct cumulative counts and scan each query | Build the hull and answer the grid |
| `ranks.monotone_cold` | Build counts and divide the sorted queries at their middle winners | Build the hull and answer the grid |
| `ranks.checked_cold` | Repeat the sorted cold comparison with identical row validation | Build the hull and answer the grid |
| `ranks.cost_grid` | Scan existing cumulative counts once per reward ratio | Search the prepared hull |
| `ranks.vs_monotone` | Use sorted divide-and-conquer on existing cumulative counts | Search the prepared hull |
| `ranks.vs_hull` | Binary search cached rational slopes on the same hull | Integer bisection with one possible exact check |
| `ranks.vs_sweep` | Sort settings and walk cached hull edges once | Search each setting in input order |
| `ranks.presorted` | Walk cached hull edges with settings already sorted | Search each sorted setting |
| `ranks.f_grid` | Compare F-beta by cross products over existing cuts | Search prepared F-beta breakpoints |
| `text.cold` | Scalar normalization and comparison | Compile and score a catalog with 96 reference groups |
| `text.vs_cold_memo` | Fill a fresh 1,024-entry memo of raw pairs | Compile the catalog and score once |
| `text.vs_scalar` | Repeat scalar comparison | Reuse the compiled catalog and caches |
| `text.vs_pair_lookup` | Aligned, prefilled dictionaries covering every required raw pair | Reuse the bounded index |
| `text.distinct` | Scalar comparisons on up to 8,192 unique pairs | Precompiled reference strings with caching disabled |

The sorted baseline uses the fact that the most inclusive optimum cannot move left as the reward-to-penalty ratio increases. It scans the middle query and restricts the remaining queries to the two ranges on either side of that winner. For the sweep, moving through settings in increasing ratio order permits a single forward pass over the same edges. Only `presorted` provides this order for free. The single-pass and cold cases include construction. In `ranks.grid_setup` only the two indexes are built inside the timer. As with the other tests they are checked afterwards. The raw histogram baseline assumes valid input. `ranks.checked_cold` times identical input checking on both sides. A missing CPU ratio means a sample was below process-clock resolution. Reuse and edit cases exclude construction for both sides. A one-time histogram scan may be better if there are no edits. A prefilled dictionary may be better if the complete set of raw text pairs is small and known. Use the comparison closest to the data already available to your application. Timing results depend on the runtime, data distribution, number of classes and host load.
