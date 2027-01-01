# When a fivefold gain saves only microseconds

A billing rule can be short even if it covers a trillion positions. Charge twice the index for the first ten items, then charge 25 for each remaining item. At length twelve the total is 140. A more awkward rule can change rates on a quadratic test that holds for exactly one position. Curve sums such rules with exact integers. Version 1.1 changes how it reads a formula, how it adds up the pieces and how many formulas can travel together.

## One formula, in memory

The original reader built a general representation and then checked its shape. The new reader recognizes the small set of operators, reads integers and collects decision boundaries while it builds the tree. It can fall back to a general decoder for valid spellings such as escaped operators. It checks even the branches that a calculation will never visit. An invalid price on an empty range must still fail.

The calculation splits the number line where a comparison can change. Within each piece the active expression is a polynomial. At an interior boundary the prefix of the old polynomial ends just as the prefix of the next begins. Subtract the two polynomials there and evaluate a single difference. Use small integers when the bounds allow it and switch to wider arithmetic when necessary. This also works for a piece just one index wide.

We changed each part independently. In the first pass over 72 transfer inputs, arithmetic alone gave a ratio of 1.25× and the reader alone gave 2.67×. The combination cut the mean of the job medians from 18.71 to 3.43 microseconds, a 5.46× gain. The reverse pass gave 5.31×. Both changes together won on all 72 inputs in each pass. The average number of heap allocations fell from 516 to 89. The same transfer set had appeared in the earlier arithmetic study, so it was familiar by this stage.

## One formula, in a new process

A program starting from a shell has to do more. It must launch, open the file, read bytes, produce output and exit. On the same Mac the sum of job medians barely moved across 96 requests. In the first pass both commands averaged about 8.42 milliseconds. The new one won 47 jobs and lost 49. In the second it won 55 and lost 41. The microseconds saved in memory make up a small fraction of an ordinary launch.

We also put each executable in a new local path and ran it twice. The new program averaged 61.78 and 63.46 milliseconds for the first execution in each pass, against 11.30 and 13.77 for the second. Even this experiment starts with a local copy of a known program. A first download, platform checks on another computer and installation could change the result.

## Several formulas ready at once

When a caller has all the inputs, one command can read a line for each request. It stores the answers until every line has passed. A bad final request leaves standard output empty. For 32 distinct formulas, separate launches of the original took 26.26 and 30.67 times as long as the new batch. One Python process using the checked library took 4.34 and 4.76 times as long. All 24 sets favored the new batch in both comparisons and both passes. With eight inputs the advantage over individual commands fell to about 7.75×.

Before timing a command, we checked 5,568 arithmetic cases and then compared both executables on 96 more valid formulas and 48 malformed requests. During timing we checked the exact output on every launch, including line order and the final newline. In all, 8,448 measured processes returned 19,392 answers. Input construction and verification were outside the measured interval. These checks are reproducible from the published files.

For an existing Go program, call the library. For several files already in hand, try the batch. For one request, measure the actual process and include the cost of getting its input ready. A queue that waits to fill can make the first answer arrive later.

[Complete results](RESULTS.md) · [Examples](RELEASE.md) · [Original plan](PLAN.md)
