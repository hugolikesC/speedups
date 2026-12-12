# Transfer of the shipped fixed-row writer

This follow-up asks whether the combined string and integer changes help programs that also calculate results, and whether they help when exporting small, prepared project views. All cases have appeared before. Use these results as descriptive comparisons on known inputs. No further writer selection or input generation is part of this study.

## Two separate comparisons

Use the frozen [application protocol](../../compare.py) and [matched calculators](../../../matched/measure.py) on all 22 streams from families I through S and seeds 988007 and 156749. For each stream use one common set of initial values, nodes, labels, targets and edit batches. Charge every calculator and writer for construction and all complete replies.

| Label | Calculator | Writer |
|---|---|---|
| Fast | Existing optimized hand program | Its own complete output, with acyclic JSON shortcuts where available |
| Whole | Hand calculator | Whole, with a precomputed permutation and JSON encoder |
| Checked | Hand calculator | Checked Python FixedRows |
| Graph | Packaged EditGraph | Checked Python FixedRows |
| Original | Hand calculator | Earlier checked C source |
| Combined | Hand calculator | Checked C source shipped in the package |
| GraphOriginal | Packaged EditGraph | Earlier checked C source |
| GraphCombined | Packaged EditGraph | Checked C source shipped in the package |

The primary comparisons are Original against Combined and GraphOriginal against GraphCombined. Each holds the calculator fixed. Compare both full application paths with Fast as well. The complete Fast program can use its own strategy to calculate and serialize results, so those differences cannot isolate the writer.

A separate export group uses all eight [project views](../../../package/real/README.md). Each of four measured project histories provides a current dashboard and a growing history, with sixteen prepared tuples per view. Compare Whole, its Unchanged variant, checked and trusted FixedRows (Checked and Trusted), checked and trusted template writers (Template and Quick), Original and Combined. The earlier duplicate of Whole under the label Special has no separate slot here. The primary export comparison is Original against Combined. Trusted methods assume valid inputs. Exclude data preparation, Git, analysis and output transport from these measurements.

## Recording

Use CPython 3.13 and 3.15 with the GIL and PYTHONHASHSEED=280173. Launch one process per group and interpreter. Build Original and Combined once in separate temporary directories with the [existing native factory](../select_rows.py). Check the Combined source byte for byte against the packaged `speedups/rows.c`. Record the two build and load intervals separately, including the original factory's setup work in its build interval. They are single observations in a fixed order. Neither is part of any reply interval.

Each case has one recorded warm pass followed by eight scored rounds. The existing schedule puts every method in every position once and every ordered pair in neighboring positions once over those eight rounds. Collect cyclic garbage before each case and the youngest generation before each method, outside its timer. Use the original `perf_counter_ns` boundaries. Start before binding a fresh calculator and writer, split immediately after the first complete reply and stop after all replies and release of the bound step. Retain every reply through the stop. After each observation compare every byte, exact reply type and input signature against the frozen reference. Reject a comparison with any failed check.

For each stream and method take the median after excluding warmup, separately for first reply and complete stream. Keep the raw observations. Compare within the same interpreter, group and interval. Report sums of stream medians and individual wins, ties and losses. A ratio greater than one for baseline time divided by candidate time favors the candidate. A per-stream minimum of competing controls uses hindsight. Keep project views separate from complete programs. Repeated seeds, related views and interpreter runs are paired evidence on a limited set of examples.
