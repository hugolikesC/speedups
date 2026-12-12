# Fast, exact scores for changing tables

This directory contains four independent Python modules. They operate on ordinary local data, such as inventory labels, inspection results and product titles. They require Python 3.10 or newer and the standard library. No installation or network access is needed.

| Task | Start here | Reused work |
|---|---|---|
| Count agreements between one column and many others over overlapping groups | [PackedScores](bitplanes.py) | One comparison bit per row per column |
| Recalculate agreement and macro-F1 after corrections | [IncrementalScores](incremental.py) | Per-label counts and the exact sum of F1 terms |
| Maintain tied AUROC, the best reward threshold and top-k counts | [RankTable](ranks.py) | A binary tree over fixed ranks |
| Compare text to one or many acceptable spellings | [TextScorer](textscore.py) | Shared token counts, a reference index and bounded caches |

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

[score.py](score.py) reads a UTF-8 CSV with distinct nonempty column names and emits one JSON object. A filename of `-` reads standard input. Rates are reduced rational strings, counts are integers, and undefined rank metrics are `null`. Input labels are strings, including empty strings. Flags must be `0` or `1`. Pass `--group` repeatedly to select overlapping groups. `packed` and `text` process chunks, with `--batch 16384` by default. Chunks do not affect the answers. `pairs` retains the rows to support `--replace edits.csv`. That file needs a zero-based `row_id` column and both named label columns. Each row replaces the values at that ID. `ranks` processes rows in one pass and retains only the counts and tree. For repeated queries use the library interfaces in one process.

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

For one unfiltered count, `agreement_counts(reference, columns, choices=...)` uses one-hot bytes for up to eight categories. Bitwise AND leaves a single set bit precisely where the labels agree. For repeated groups with at most 256 categories, interleaved byte lanes let the interpreter's native integer operations compare many rows together. Larger alphabets use general equality. Counting a group takes one integer intersection and a population count per column. The packed data occupy one bit per row per column plus object overhead. Building the index reads every column. Reuse pays off when many group counts are needed.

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

## Compare titles and tags

~~~python
from textscore import TextScorer

catalog = TextScorer([["Blue Lake", "Lake Blue"], "oak oak elm"])
assert catalog.evaluate([" BLUE lake ", "elm oak"]) == {
    "exact_match": "0.500000", "f1": "0.900000"
}
~~~

Normalization applies Unicode NFC, case folding, NFC again, and whitespace splitting. It preserves punctuation and repeated words. Exact match requires the same token sequence. Multiset F1 is twice the sum of minimum token counts divided by the combined token count. Empty against empty scores one, and empty against nonempty scores zero. Each metric uses the best of the accepted references. `score_many` returns exact per-item pairs. `mean` gives exact means, and `evaluate` rounds once with ties to even. Pin the Unicode database version for comparisons across runtimes.

Identical normalized references share storage. Large reference sets have a token index so a candidate only visits references sharing a token. The caches are bounded by entry count, independent of compiled reference storage. A small vocabulary and repeated comparisons are favorable. With high diversity, cache handling can dominate. Set `cache_size=0` to disable memoization.

## Verify and benchmark

~~~sh
python3 -B check.py -v
python3 -B bench.py --rows 65536 --bins 4096 --groups 12 --edits 32 --repeat 5
python3 -B bench.py --only ranks --json
~~~

[check.py](check.py) runs examples, randomized and exhaustive comparisons to direct definitions, invalid-input tests, cross-module agreement, the CSV fixture and miniature versions of each benchmark. The scalar checks include tied and empty groups, atomic batches, very large counts, short token multisets and Unicode edge cases.

[bench.py](bench.py) generates inputs from seed 867 by default. Each method runs an untimed correctness pass. Measured samples alternate which implementation runs first. Every timed answer, including each intermediate correction, is checked for equality outside the timer. Output reports the ratio of median reference time to median indexed time. A ratio below one means the reference won. `--json` includes all wall and process CPU samples in nanoseconds, with reference samples first. Throughput counts actual pairs, group-by-column counts, rows or edits with a report after each edit. Fixture generation, CSV parsing and JSON formatting are outside the benchmark.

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
| `text.cold` | Scalar normalization and comparison | Compile and score a catalog with 96 reference groups |
| `text.vs_scalar` | Repeat scalar comparison | Reuse the compiled catalog and caches |
| `text.vs_pair_lookup` | Direct lookup in a prefilled dictionary of every distinct raw pair | Reuse the bounded index |
| `text.distinct` | Scalar comparisons on up to 8,192 unique pairs | Precompiled reference strings and a cache of 128 entries |

The single-pass and cold cases include construction. Reuse and edit cases exclude construction for both sides. A one-time histogram scan may be better if there are no edits. A prefilled dictionary may be better if the complete set of raw text pairs is small and known. Use the comparison closest to the data already available to your application. Timing results depend on the runtime, data distribution, number of classes and host load.
