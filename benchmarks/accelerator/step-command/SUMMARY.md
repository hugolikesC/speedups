# A repeating schedule in one short command

Start a shift with ten items. Three arrive, then one leaves on the next shift. The schedule repeats. A manager wants the stock at the end and the sum of the closing counts. After three shifts the counts are 13, 12 and 15. The [example](RELEASE.md) prints 15 and 40. Run the same file with two trillion shifts and the question still asks for only two numbers.

A complete pair of shifts adds two items and increases the running sum by twice the starting stock plus five. Once we have the rule for a pair, applying that rule to itself gives the result for four shifts. Another composition gives eight. The powers needed for a particular number of pairs are exactly the set bits in its binary representation. An odd final shift can be applied directly. Every step in the schedule reads the old fields together. A sum updated with the new stock must explicitly include the change in that stock.

## First find what repeats

We tried twelve solvers capable of large integer arithmetic and twelve that can decline an input. The [selection](SCREEN.md) used 11,520 calls across 96 familiar jobs. A decline paid for both the attempt and the fastest complete solver. Trying a shortcut first had to save at least five percent overall to earn a place in the command.

[CO](engines/CO/README.md) examines consecutive changes across complete periods. With an affine update, each change follows from the previous one by a fixed linear map. Two equal changes will remain equal. If consecutive differences of changes agree, the changes grow by a fixed amount and their accumulated sum has a triangular term. These identities can avoid most matrix arithmetic. Uncertain integer bounds can still force a refusal.

[AS](engines/AS/README.md) composes a complete period and squares it. It tracks nonzero coefficients, uses machine arithmetic when the result fits and promotes individual cells to arbitrary precision. It handles the remaining partial period in order. The selected command tries CO and uses AS on a refusal. In the independent check, 19 of the 192 command jobs needed that second path. The calculation has a 4,096-bit budget for powered matrices and state values.

## Time the command, including setup

We pinned the source before opening 24 more applications. Each had four horizons. Over the 96 reserved jobs the installed Python 0.25.0 package took **4.35× and 3.88×** as long as the compiled program. The compiled version won every job on both passes. At two million individual updates per job the literal Python loops took 5.29 seconds across 24 job medians in pass one. The compiled command took 311 milliseconds. The second pass gave 4.64 seconds and 310 milliseconds. Those ratios are 17.01× and 14.96×.

For twelve updates the literal loop in a fresh Python process took 4.78× and 4.11× as long as the Go command. In a running interpreter [a short direct loop](../periodic/RESULTS.md) had beaten the general Python method. Starting an interpreter to run twelve updates changes the comparison. A caller already inside Python should time its own call before choosing to launch another program.

The strongest general control ran AS alone, with the same input and output code. Across the reserved jobs it took 0.998× and 1.022× as long as the release. The selected arithmetic saved time in development, but launch costs largely hid the difference. Two million updates also gave less separation than a calculation-only comparison would suggest.

All [8,160 process launches](RESULTS.md) returned the expected arrays on one Apple Silicon Mac. Each median used five interleaved launches. We reversed both orders and changed Python versions for the second pass. Reading prepared inputs, calculating, capturing output and exiting were timed. Building, installing and writing files were separate. File pages could be warm. At 10¹⁵ updates the command still returned a result on every job. No literal loop ran that far, so the study gives no direct ratio there.
