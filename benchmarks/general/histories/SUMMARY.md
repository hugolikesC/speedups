# What a faster ranking saves when the file arrives whole

A tool receives a source file after every save. It counts keywords, tracks the number of line breaks and displays eight entries of interest. Several operations can reuse work. Discovering what stayed the same costs time, and that cost can consume almost all of the gain. The [complete timings](RESULTS.md) put both sides of that trade on one public file.

The input is a sequence of 58 versions of this project's verification script. It begins at 3,524 bytes and reaches 18,355 bytes. The stream totals 555,097 bytes. Each method starts from scratch and keeps state only during that stream. The two interpreter builds ran on one Apple silicon host. Each complete job had a warm pass and six measured passes. The results below use the medians on CPython 3.13 and 3.15 in that order. The faster control for each job is selected after measurement.

## Reusing the same bytes for two different computations

SnapshotReducer matches regions of consecutive versions. It takes a function that summarizes one piece of data and a second function that combines two neighboring summaries in order. Splitting input at any byte boundary must produce the same final answer. With text tokens, retaining enough information about partial words matters. Counting each piece as a separate file can turn one keyword into two unrelated fragments.

In both reductions, the callback saw 114,951 bytes, or 20.71% of the input. It ran 93 scans and 237 merges. Those figures omit comparisons used to discover reusable content and work maintaining the summary tree. The clock includes them.

For keywords, the faster full scan took 6.55 and 6.79 milliseconds. The package took 2.15 and 2.25 milliseconds. This gives **3.05× and 3.02×** across the complete history. For linefeeds, a direct byte count took 0.43 and 0.20 milliseconds. The package needed 0.54 and 0.46 milliseconds. Identical reductions in callback input produced opposite timing results. The value of the work avoided determined whether reuse paid.

## What the ranking service actually receives

For one task, fix the vocabulary of 176 names seen in the first file. Rank those names by frequency as the file changes. For a second task, rank the first 128 rows by their byte lengths, using −1 for a missing row. Return the best eight IDs after every version, resolving ties by position. The full answer history is checked. The controls sort all positions or use a heap. The package checks its input and keeps likely replacements near the ranking boundary.

The distinction between having and finding changes is measurable. With an initial score table and just the subsequent 447 vocabulary replacements, TopK took 0.27 and 0.23 milliseconds. Its ratio against the faster control was 1.75× and 2.03×. From complete files, the runs took 11.98 and 12.65 milliseconds. Sorting from the same files took 12.07 and 12.69 milliseconds. The gaps are under one percent. There is no convincing end-to-end gain on these observations.

The row problem shows a more severe limit. The 57 transitions contain 1,190 score replacements. Twenty-one transitions have none, but eight touch at least a quarter of the positions. One touches 120 of 128. The package lost to sorting even when supplied with the changes. From the whole files it needed 1.02 and 0.98 milliseconds against 0.67 and 0.70 for sorting.

## Deployment decision

An editor already reporting changed scores can use the supplied results as a starting point. A watcher that sees only files should start with the complete results. For expensive keyword summaries, try ordered reuse. Keep a direct byte counter for cheap line statistics. Check time through the first answer, memory and the cost of discovering changes on the actual sequence of saves.

The [replay instructions](README.md) rebuild every version without a network connection. This is one changing file. The two Python builds share the same data, so the observed gains remain tied to the test.
