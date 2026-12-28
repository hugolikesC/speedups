# Complete local-link checks with two extraction patterns and four resolvers

A faster search expression or path resolver can save much less time once a program reads, decodes and walks real projects. Test their combination in a single page-checking task. Use the three fixed revisions of this repository from the [earlier path design](../PLAN.md). They share a history and were already known. No other fixtures enter the timed comparison.

| Tree | Revision | Files | Pages | Local link occurrences | Distinct base and decoded target |
| --- | --- | ---: | ---: | ---: | ---: |
| Early | 7dcd5d357cf0e5ba598617a386a899664e44ed0a | 646 | 134 | 706 | 579 |
| Middle | 5b33905679d788483e90c11cb14e45f6034b2053 | 2,674 | 718 | 3,862 | 2,429 |
| Late | 04fff454477712fb114aefa1ddb41d044ab47a67 | 5,619 | 1,725 | 5,610 | 3,749 |

## Enrollment and correctness

Pin the harness, this plan, both package implementations, the package initializer, [controls](../controls.py), [fixtures](../fixtures.py) and all three old metadata checksums before recording. Build each trusted static tree in a new temporary directory. Recreate tracked regular file names, restore Markdown contents and check the Git blob identities. Other files are empty placeholders because only existence matters for them. No checkout or execution of historical source is needed.

Before timing, use the earlier resolver and extractor to reconstruct all ordered requests and reference answers. Require the complete frozen metadata checksum, including tree contents, ordered pages with links, raw labels, decoded targets, counts and answer bytes. Every historical target must succeed. Also save a digest of the page traversal order, including pages with no links. Check the reference again after all passes.

The result of each pass contains every visited page in order and every link occurrence as a tuple of source page, captured label, base directory, decoded target and Boolean outcome. Check it against the complete reference after stopping, including exact Boolean types. Comparing only the success sequence could hide repetitions or permutations because all answers on these trees are true. Any disagreement, source drift or malformed record stops the comparison.

## Eight variants

Every resolver is paired with each extractor. The three prior controls are **Normal** (resolve each target, check containment and existence), **Memo** (cache entire requests for this pass) and **Prefix** (also cache details of resolved path components). **Index** constructs `speedups.pathindex.PathIndex` and calls its `contains` method. The reference accepts an existing directory and rejects targets outside the canonical project root. The tree must stay unchanged throughout the run.

Compile one pattern per pass. Use the following exact expressions with a literal closing parenthesis required by both.

~~~python
original = re.compile(r"(?<!!)\]\(([^#()\s]*)(?:#[^)]*)?\)")
guarded = compile_guarded("](", "!", r"([^#()\s]*)(?:#[^)]*)?\)")
~~~

The guarded version consumes the marker before checking that it was not immediately preceded by a literal exclamation mark. Both variants extract precisely one capture. This is the historical verifier's narrow link convention. A fragment can contain whitespace. Skip empty labels and labels containing a colon before percent decoding. Keep duplicates and check every occurrence.

## Clock and design

Use regular GIL CPython 3.13 and 3.15 on the same POSIX host, PYTHONHASHSEED=280173, automatic garbage collection on, no site initialization or bytecode writes. Use one process at a time. Run the trees in Early, Middle, Late order. Force a full collection before each tree's passes. Before **every** pass, including warmup, collect generation zero and call `re.purge()` outside the clock. This forces fresh pattern compilation. Other interpreter and filesystem caches can remain warm.

Use `perf_counter_ns` around a complete pass. Include creation of the root Path from its canonical spelling, fresh resolver construction, pattern compilation, sorted directory traversal, reading and UTF-8 decoding all pages, extraction, filtering, percent decoding, base construction, every lookup, tuple construction and synchronous release of local checker references. Keep the ordered output alive past the stop. Exclude setup of the temporary filesystem, imports, reference generation, root canonicalization, verification, output disposal and reporting. Collection of cycles and eviction of cached regex objects can occur later.

Record one first pass for each method and exclude it from scoring. Use eight scored rounds. Label the methods by a deterministic permutation keyed by tree. Add each offset modulo eight to the sequence 0, 1, 7, 2, 6, 3, 5, 4 and map the indices through that permutation. Order these rows by a separate tree-dependent digest. Each method appears once in each position and every directed adjacent pair occurs once. Each pair runs in each relative order four times.

## Quantities

Use the sum of sorted readings four and five for twice each median. Display milliseconds and compute wins and ties before rounding. Compare Original divided by Guarded for each resolver and tree. Report the sum of the three medians for each fixed variant and ratios of these sums. Also show Index/Guarded against Normal with each expression and against the fastest Original resolver per tree. The latter comparison favors the reference by choosing it in hindsight. Do not combine separately measured parsing and lookup times to infer a total.

This pass includes more detailed ordered results than the earlier Pages experiment. Use only within-study times for comparisons. Host load, cache state, path depth, filesystem behavior and the mix of page sizes and links can change the outcome. This design gives no latency or general performance guarantee.
