# Does the search shortcut survive file reads and program launch?

The [first comparison](../RESULTS.md) started with the files in memory. It chose BY before testing the project files. Now take that particular implementation unchanged and ask how much of its advantage survives process launch, file reads and exact output. These are follow-up measurements on known search jobs. The results cannot estimate performance on unseen collections.

## Test the complete command

Use the same 100 combinations of project files and authored term lists from the [in-memory test](../PLAN.md). Make one file per document and one LF-separated list of terms per query before starting the clock. Supply file names on the command line in the same order to every program. Include opening the files, preparing the matcher, answering the query, emitting JSON with one list of matching line numbers per file, collecting its output and waiting for exit. Exclude installation and the initial setup of these test files. A new process runs for each observation. Allow operating-system file caches. Do not build or reuse a search index.

Measure six programs. The five Go builds have an identical front end. Change only the function used to match the terms. The sixth is a standalone Rust program with the same valid input and output contract.

| Name | Operation |
| --- | --- |
| speedfind | Selected byte-pair filter and fallback, BY |
| direct | Repeated Go byte search, files on the outside |
| outside | Repeated Go byte search, terms on the outside |
| trie | Second on the original selection set, BH |
| pairs | Third on the original selection set, AE |
| ac-control | Rust aho-corasick with overlapping matches, breaking if every word was seen |

Set the Go runtime to a single logical processor for these tests. Use five shuffled blocks per job in two passes. Reverse the order of jobs and programs on the second pass. Report the sum of per-job medians against each other program and against the faster simple search per job. Separately show the fastest of the other three multi-pattern programs for each job. That last comparison is an optimistic reference that uses the results after the fact.

Use at least 1.10× on sums in both passes before claiming a gain at a given size against a particular control. Keep the small cases, losses, medians and absolute times. With 1,024 terms the four measurements per pass all use the same terms in four collections. A single overall ratio would mostly describe the cost of those few large requests.

## Checks

Check every stdout byte against Python literal membership and line numbering. The command also has an optional readable output format. Test it separately. Exercise invalid inputs, file and size limits, empty documents, duplicate and overlapping terms and non-text bytes. Independently generate [additional cases](cases) for the selected strategy, including frequent candidate pairs, suffix links and changes of strategy in the middle of one batch. These checks include arbitrary bytes, so they operate directly on the in-memory matcher. A term containing a newline cannot be supplied as one line of the command's terms file.
