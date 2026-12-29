# First-call study of a Markdown heading index

A documentation checker needs the heading list for each locally linked page. Two links can point to the same page even when their source documents and literal destinations differ. This study asks whether a two-stage map can avoid scanning the same text repeatedly, and how it compares with short, purpose-built alternatives. The corpus and task come from this project. They do not represent an independent sample of repositories.

## Fixed corpus and selection

Use every tracked `.md` blob in [revision c6df6b5](https://github.com/hugolikesC/speedups/tree/c6df6b581edf1bdd4b9f9fbedf5dd04d752cb649) of speedups. The [manifest](corpus.json) pins 2,983 files, 15,402,531 bytes in total. Decode their exact UTF-8 bytes without line-ending conversion. Sort paths lexically, then follow document order.

[The parser](links.py) defines a deliberately narrow grammar.

* Split on LF. A line with at most three leading spaces and a run of at least three backticks or tildes opens a fenced example. Only the same marker, at least as long, with no trailing text other than spaces or tabs, closes it. Ignore these fences and their contents. Registration rejects unclosed fences.
* Outside fences, take one-line inline links with no square brackets inside the label, no immediate image or escape prefix and a nonempty parenthesized destination containing no whitespace, parentheses or angle brackets. Skip simple backtick spans using the fixed `INLINE` expression. Complex nesting, reference definitions, HTML and a general Markdown renderer are outside this task.
* Number matched links from one within each source, including other files and remote destinations. Record the Unicode character span of each Markdown candidate, counting from zero with an exclusive end. Remove the first `#` and following fragment for lookup. A fragment alone points to the source page. A trailing slash implies `README.md`. Other local candidates must end in `.md`. Accept ASCII letters, digits, dots, underscores, hyphens and slashes in the path. Exclude absolute paths and schemes. Resolve relative to the source directory, collapsing dot segments. Escapes above the repository and unresolved targets get no timed event. Keep their original spans and report them.
* For each target, retain all headings beginning with one to six hashes after at most three leading spaces, outside fenced examples. A space, tab or line end must follow the opening hashes. Trim surrounding spaces and tabs and a separated closing run of hashes. Preserve inline markup, duplicates, empty headings, levels and order. A page with no headings has an empty index. This task does not validate fragment names.

The non-timing audit found 8,631 matches, including 95 external and 4,210 other destinations. Of the 4,326 Markdown candidates, 4,018 are explicit files, one is a same-page fragment and 307 point to directories. Of those directories, 102 lack a tracked `README.md`. This absence alone does not imply a broken link to the directory.

## Tasks and methods

An input is an exact tuple of distinct `(source, ordinal, literal)` records. The first function normalizes a target path. The second reads an immutable in-memory document and returns `(path, tuple_of_headings)`. Each heading is a pair of an integer level and a string title. Return one answer per occurrence as an ordered tuple. A separate component-by-component resolver and line-oriented heading parser supply independent expected answers.

**All** keeps 4,224 resolved records from 553 source files. A fresh scan per occurrence covers 27,667,939 UTF-8 bytes. **Unique** keeps the first occurrence of each of the 1,633 normalized paths in the same order. It covers 10,096,132 bytes and removes opportunities to reuse the final calculation. Both tasks use identical target texts, including four pages with no headings. The sizes differ, so compare methods within a task.

| Method | Work inside the operation |
| --- | --- |
| Direct | `tuple(map(finish, map(target, events)))` |
| Dictionary | One pass with a new dictionary of answers per normalized path |
| Cache | Nested map with a new `functools.cache` wrapper around finish only |
| Portable | Import and call `speedups.first.map_stages` |
| Bundled | Import and call `speedups.first.map_stages_bundled` |
| Indexed | Use consecutive source runs, a directory prefix and two dictionaries for literal and normalized destinations |

All arms perform their own path resolution and use the same heading scanner. Indexed also avoids general path normalization for a simple filename. No arm receives normalized destinations, an existing heading index, measured costs or a prior call.

## Registration and measurement

Before timing, lock this plan, study programs, the Markdown manifest, the complete matched candidate spans and the independent input and answer digests. [The protocol](protocol.py) pins the 0.21.0 release archives and the package files used for CPython 3.13 and 3.15. Use the matching Apple Silicon wheels on the same arm64 Mac, regular GIL interpreters, automatic garbage collection enabled and `PYTHONHASHSEED=813269`. Do not fetch missing sources or packages.

For each build, run six rounds of each task. Use the method order in the table as the base list. Index it with `(0, 1, 5, 2, 4, 3)`, rotating labels by round number, task index and the seed modulo six. Reverse the order on 3.15. Alternate which task leads a round. This balances each position and each ordered pair of neighboring methods inside a task. There are 72 separate processes per build. An optional five-arm run omits Bundled and uses five label rotations of `(0, 1, 4, 2, 3)` followed by their reverses. Keep such results separate.

A new interpreter performs each operation once. Before the clock, load the common workload definitions, the original event records and all target texts into memory. The wheel has already been unpacked and ordinary timestamp bytecode prepared. The clock uses `perf_counter_ns` from dispatch through the full return, including Speedups import where used, lookup creation, normalization, heading extraction, allocation and output construction. It excludes obtaining the corpus, discovering links, loading the supplied data, interpreter startup, wheel setup, result verification, serialization and exit. Processes can share operating-system state and filesystem caches. This measures a first operation with input data ready.

## Analysis

For each build the primary comparison is the median Direct time divided by the median Portable time on All. Report Bundled, the dictionary, the cache and Indexed on both tasks alongside it. Show paired wins, ties and losses in each round before rounding, as well as the range of durations. A ratio above one favors the compared method. Report each failure and withhold an affected aggregate when a method fails any observation for that task and build. Keep all observations, without trimming, replacing outliers or selecting a method after measurement.

Check the exact tuple structure and all ordered values after every call. Archive verification checks the source lock, data audit, method order, build metadata, complete result fingerprints, failures and integer durations without Git or a wheel. Replay reconstructs the tasks and runs them without measuring. It cannot establish the accuracy of elapsed times.
