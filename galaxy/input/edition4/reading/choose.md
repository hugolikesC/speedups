**You have a file of readings. Do you need the first ten by priority or the whole file in order?** In one factory test, all 32,768 priorities tied. The full list took a median 27.28 ms with Sortfile’s default and 25.32 ms with `--eager`, which sorts everything up front.

## File → ranked lines

For a trusted file that fits in memory, check the three required fields in [[Manual · Order labeled records with Sortfile]]. Sortfile returns the original lines in priority order. Labels break ties, ignoring case. At equal priority, `Ash` comes before `Oak` even if it arrives later. `Ash` and `ash` keep their input order.

Time both modes from launch through output and exit. [[How much faster can one command return the right rows]] covers the factory test and a print shop that needed just the next job.

## Markdown → heading index

Run `speedindex` on a trusted folder or ZIP to list heading levels and titles by file in JSON. Its Markdown rules are limited. Try the same heading twice in a note and once inside a fenced code example. Expect two entries.

[[How long does it take to index 500 notes]] measures the complete command. Obsidian startup was outside the test. For text already in memory, see [[When to use a prebuilt heading scanner]].

## Python tuples → ranked rows

For rows already in memory, pass field numbers to `rank_columns`. Count from zero. Try Columns for short lists. If you also request full lists, compare it with Automatic, which chooses a method by row count and requested length. On Python 3.15.3, Automatic lost to Columns on 83 of 99 synthetic jobs yet took less time in total.

[[Manual · Select a stable prefix by column number]] · [[How 16 wins paid for 83 losses]]

## Short text or byte labels → a partial list

Try `speedups_prefix.rank(rows, 0, 1, limit=512)` on records with two comparable fields. The separate [Prefix wheels](https://github.com/hugolikesC/speedups/releases/tag/prefix-v1.0.0) use more memory to put related records together. The [measured ratios](https://github.com/hugolikesC/speedups/blob/85dda17b886960de6e816f0f2a438b8874b79295/benchmarks/accelerator/rank-prefix/RESULTS.md) include both wins with short labels and losses on descending train departures.

[[Rank a list by reading short key prefixes]] · [[One extra result can make a ranking faster]]

## Repeated labels → one answer per row

Different orders can share a product name. If cleaning depends only on the name and calls are safe to skip, clean each distinct name once. Store the result in a dictionary under the original name. Compare with cleaning every row. Include a batch of unique names. After edits, recheck each input the calculation used, even a field that was missing.

[[When the plain dictionary wins]] · [[What must stay true after an edit]]
