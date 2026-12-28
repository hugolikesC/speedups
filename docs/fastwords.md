# Track the most frequent words across document edits

A document may arrive as a complete byte string after every edit. This example combines [edit detection](fastdiff.md), token-boundary repair and a [ranking index](fasttop.md). The IDs and token rules match the portable [WordRanking](words.md).

~~~python
from speedups import fastwords

paths = fastwords.build("word-build")
WordRanking = fastwords.load(*paths)
index = WordRanking.from_first(b"blue red blue green", 2)
assert index.vocabulary == (b"blue", b"green", b"red")
assert index.apply(b"red red blue") == (2, 0)
assert index.apply(b"green blue blue green") == (0, 1)
~~~

The build needs an empty or new directory, a C11 compiler and the matching headers for regular GIL-enabled CPython 3.10+ on Linux or macOS. Reuse the paths with the same interpreter and platform. Load only trusted libraries. To skip the build entirely, use `from speedups.words import WordRanking`.

For a known vocabulary, construct `WordRanking((b"green", b"blue", b"red"), 2)`. Words are case-sensitive runs of ASCII letters, digits and underscores beginning with a letter or underscore. A whole run that starts with a digit is ignored. The vocabulary is fixed. Unknown words do not enter the ranking. Ties go to the earlier ID. Previous immutable replies remain valid. Call `clear()` to drop the document and derived scores while keeping the vocabulary.

## What is reused

Equal snapshots return the previous answer. On a local edit the detector removes equal ends, then the planner widens the changed regions to safe separators. For a large remaining region it looks for an equal interior block containing a separator. The default checks the old offset first, which can disambiguate repeated text cheaply. Each split is backed by exact bytes. The two sides can then be examined independently. A displaced match also works, even if it was a different occurrence of a repeated passage.

The counter subtracts words from the old gaps and adds words in the new gaps. Only changed totals go to the ranking index. A short input or an expensive gap plan falls back to a fresh count. Full snapshots still cost at least the work of verifying the shared bytes in the worst case. Supplying actual edits can be preferable when the caller has that information.

## Isolating individual components

`fastwords.load(diff_path, top_path, native_top=False)` keeps the portable ranking algorithm. `native_diff=False` selects the portable block planner. Pass `None` for a disabled library. `aligned=False` disables the first alignment probe in the native planner. These switches let the [tests](../tests/test_fastwords.py) compare outputs for each combination. They also make it possible to measure the cost of each stage including fallback. Compilation and loading are one-time costs to account for in a short job.
