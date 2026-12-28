# Updating a complete answer after a small edit

A text editor can know that the user inserted three bytes. It should not have to rediscover the change by reading the whole file. This experiment asked whether one editor could update answers for many different applications using only that interval, the new bytes and two functions.

The first function summarizes any sequence of bytes. The second joins the summaries for adjacent sequences in the original order. Joining must give the same result as reading the combined sequence. A word counter, for example, needs to know whether the left piece ends in a word and the right one starts in a word. If both are true, joining the pieces can turn two counted words into one. The editor itself never looks inside the result. This also lets it handle an immutable answer that cannot be hashed or compared with another answer.

## A choice made before seeing the tests

Five independent editors competed on [twelve development streams](development.py). The [rule](PLAN.md) chose H by the geometric mean of complete elapsed times relative to a full scan on CPython 3.13. We published the [decision](choice.json) before opening eleven new programs with two seeds each. Measurements include a fresh editor, the initial answer, every revision and destruction. The harness retained the answers until the clock stopped, then checked their types and values against complete scans.

[H](H/README.md) keeps a balanced tree of pieces. Each branch remembers the combined answer for its children. An edit discards covered branches and repairs the joins. The editor also keeps a small region open around the cursor. Repeated typing inside that region can reuse the answers for the text on both sides. Appending to a nonempty document can take one scan of the inserted bytes and one join. Jumping into a lengthy piece can still require reading most of it.

## How large was the gain?

On 2,037 answers across the 22 new streams, H passed 18,096,216 bytes to the scan function. Complete scans passed 155,354,710. These counts include initial construction and say nothing about copying, tree maintenance or the cost of a join.

The [elapsed times](RESULTS.md) showed a geometric mean speed ratio of 7.329× over complete scans on 3.13 and 7.333× on 3.15. H won 21 of 22 streams on each. Against a much stronger baseline that reused summaries for 4 KiB blocks, the ratios fell to 1.579× and 1.750×. H won 18 and 20 comparisons respectively. Every application specialist beat H on its own input in both versions.

A manuscript word counter provided the largest individual speed ratio on 3.13 at 49.186× against a full scan. An edit to a binary file with a cheap checksum went the other way. Its ratio was 0.760×. A peak result is a poor forecast. Related seeds are repetitions of a design and the individual times varied considerably. Both interpreters shared one arm64 Mac with other work in progress.

## Changes from real files

Two [repository histories](project/README.md) supplied 58 versions of a source file and 64 of a report index. H improved over full scans on both files. The geometric means were 1.880× on 3.13 and 2.452× on 3.15. The block baseline beat H on one file on 3.13. The specialist won all four comparisons.

The replay provided each change as one interval. Reading Git history and finding the changed interval were outside the clocks. That matches a caller which already has the edit. A program handed two entire files faces an additional problem. Even checking whether they are identical can require examining every byte.

## Where this applies

Look for a small ordered summary, a reliable source of edits and frequent requests for complete answers. Include the cost of constructing the first answer. If users rarely ask again, or the scan already takes a few cheap operations, a contiguous buffer may be preferable. The [driver](trial.py) and [work counters](C/README.md) provide separate ways to check the time spent and the computation avoided.
