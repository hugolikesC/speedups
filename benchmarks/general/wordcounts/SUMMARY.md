# Recounting the edited words instead of the whole document

An editor sends a complete file after every save. A tool has to display the eight most frequent names from a fixed vocabulary. It gets no change list. An earlier [end-to-end test](../histories/RESULTS.md) found less than a one percent difference between updating a live ranking and sorting scores afresh. Nearly all of the work lay in finding the scores. A change to that part of the algorithm made the complete task over four times faster in each of 16 fresh processes on the same public history.

## What changed

Consider a word split between two pieces of data. A byte edit can turn a separator into a letter, making two tokens into one. Merely adding the inserted letters to a tally would miss the two removals. The method has to find matched regions and also prove that skipping each region leaves the same tokenization.

Compare old and new versions from both ends with exact byte comparisons. These comparisons can match long stretches even after an insertion shifts their offsets. Bring the edges back to safe cuts where a word cannot cross the boundary. A large changed middle may contain intact blocks as well. The method looks for a shared window of 192 bytes and partitions at a matching separator. Two levels of subdivision limit the work spent searching. A match at an unexpected location can leave a larger region to count. It cannot justify skipping unequal bytes.

The remaining gaps contain whole words. Remove counts from old gaps and add counts from new ones. Insert separators between unrelated gaps when processing them together. The untouched pieces contribute identical counts in each version. A full recount handles costly or uncertain cases. The ranking receives absolute replacements by ID. Higher counts win, with smaller IDs first on ties. Every version returns a complete immutable answer.

## What was measured

The input consists of 58 successive versions of one public source file. All methods derive the same 176 names from the first document. Each token consists of ASCII letters, digits and underscores. A leading digit excludes the whole token. Words first seen later never enter the vocabulary. The [original comparison](RESULTS.md) passed 43,304 bytes to the incremental token counter over 555,097 input bytes. That diagnostic includes separators added to combine gaps. It excludes the byte comparisons that located reusable pieces. The clock includes them.

The [package class](../../../docs/words.md) adds explicit state handling and checked inputs. The [repeat study](repeat/RESULTS.md) compared it to the experimental method and four full counting approaches. Each method paid for vocabulary creation, all outputs and disposal of the engine. Each of eight new processes per interpreter ran twelve balanced measurements after warmup. Compare the best full-count median with the package median inside each process before taking the median of those eight ratios.

On CPython 3.13 the median gain was **4.46×**, with a range of 4.30× to 4.54×. On CPython 3.15 it was **4.67×**, ranging from 4.50× to 4.82×. The fastest complete recount used byte translation followed by splitting and counting. Against the earlier incremental prototype the package ratios were about 1.005 on both builds. That small difference gives no strong reason to choose one implementation for its speed.

## Where the saving ends

All 16 first replies took longer with the package than with the fastest full count. A tool that ranks a single document has no later updates on which to earn back setup. The same problem can arise with many unrelated documents or very long unbroken tokens. Repeating a file history tests process variability. It leaves the wider question of application coverage open.

[Run the checks](repeat/README.md) before timing a new sequence. Include both directions of a change, ties, words that disappear, and complete replacements. Keep the first response separate from the cost of the entire stream.
