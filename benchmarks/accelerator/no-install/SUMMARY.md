# Skipping installation on a first run

A person with a local copy of a program might want to run it on one catalogue and move on. If an installation costs hundreds of milliseconds, the option to import one small source file changes the decision. We tested three ways to use the two-stage operation without installing a package. On the larger catalogue with shared product labels, the **single Python file beat direct evaluation in all ten paired launches** across two versions of Python. A simple dictionary was still faster by median on both.

The [experiment](PLAN.md) used 200 fresh interpreters on one Apple Silicon Mac. Each of two builds saw five seeds, two catalogue sizes and two kinds of input. Five methods ran on each of those 20 jobs. Their positions rotated across seeds and reversed on the other interpreter. The comparisons below give CPython 3.13.18 first and 3.15.3 second. The cases came from the [installation study](../new-install/RESULTS.md). Every method received a fresh measurement here.

## What one file bought

All catalogue rows have a unique record ID. Each method extracts the label before a tab, normalizes its Unicode form, folds case and cleans up whitespace. The final answer is a complete tuple in input order. With 131,072 rows and 128 distinct labels, the direct expression took 157.14 and 156.48 milliseconds. The [5,636-byte module](../../../examples/drop-in/README.md) finished in 108.90 and 97.61 milliseconds. The ratios were 1.443× and 1.603×. It contains the same portable function bodies as the package, exported and checked against a pinned source revision.

The dictionary control took 96.17 and 90.76 milliseconds. It prepares every label, constructs a fresh table, converts each distinct label once and expands the answers. It knows the two functions succeed on the input and can safely prepare later labels before finishing earlier ones. The portable API handles mixed values and preserves the order of callback errors. A caller who can make the stronger assumptions has an inexpensive alternative.

## A faster loop can lose the race

A second route imported Python code from the verified portable wheel. It took 116.61 and 102.79 milliseconds. The third validated the native wheel, staged three files, loaded the extension and cleaned up its temporary directory. Its median launch times were 145.18 and 144.33 milliseconds. That was still an improvement over direct for this case. It lost every pairing against the dictionary.

The native computation itself was fast. Its median interval for the large shared catalogue was 22.48 and 22.96 milliseconds. Its setup alone took 55.58 and 58.44. The single file took 31.97 and 27.77 to compute and just 1.88 and 1.75 to set up. Each component has its own median. Adding those medians will generally give a different value from the median of complete launches.

The three routes differ in how much of the package the user needs. The source file offers only the two portable maps. The ZIP example imports from the complete pure Python wheel. The native example needs the right arm64 macOS binary for the running CPython version and a temporary directory.

## Where to stay direct

With every large label unique, direct Python beat every one of the three Speedups methods in every pairing. With just 256 records and shared labels, the single file took 48.10 and 40.98 milliseconds against 42.92 and 39.25 direct. Grouping values only helps if the saved work covers the cost of looking for it.

The clock started before spawning the process and stopped at the complete-answer signal. It covered reading the file and all code loading, including runtime checksums on both wheel paths. Ordinary local source files were trusted. No method paid for a download, disk cache flush or transferring the tuple back to the controller. The [full table](RESULTS.md) includes individual losses and the paired counts. For short jobs, compare a direct expression and a dictionary on real data before introducing a package.
