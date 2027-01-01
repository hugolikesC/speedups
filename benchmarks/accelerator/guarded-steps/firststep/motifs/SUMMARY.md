# A million bytes, a handful of updates

Imagine a row of sensor readings repeated across a file. Processing one row and multiplying its answer by the row count sounds appealing. That gives the wrong answer for many useful programs. A running position changes the contribution of the next reading. A counter may change which branch the program will take. An overflow could occur partway through a row even if the final value fits.

The new FirstStep experiment separates two questions. Are these rows actually the same? If they are, can we prove how the state changes across all remaining copies? It receives the expanded bytes and looks for a likely spacing. It then compares whole slices to verify the proposed repeats. It has to read those bytes. The saving comes from avoiding the program's operations on each of them.

Sometimes the complete state at the end of a row matches a state seen at an earlier boundary. With the same future bytes and no hidden inputs, the computation must repeat. Other times a total keeps growing. The engine uses six observations to suggest a polynomial for each field. Starting with the actual latest state, it symbolically executes the entire row and checks that the result is exactly what the formula predicts one row later. Arithmetic bounds and branch decisions must hold for every claimed copy. Failed guesses leave the ordinary engine available.

We fixed the method before opening twelve new byte programs. One finds the center of mass information for a series of weigh stations. Another follows a level meter with different attack and release speeds. Other tasks include ordered event counts, carton packing and measuring peaks in a rail profile. Each program had both a literal loop and a separate Python implementation. Neither was written to take advantage of the test data repeating.

On the first pass a 17-byte word filled a million bytes. The second pass used a 43-byte word and reversed the schedule. Across all twelve programs the first pass skipped 11,998,855 of 12 million updates. The second skipped 11,996,871. The source, expanded bytes and module path were ready. Each request paid for import, analysis, proofs, any compilation and the first returned answer. We reused no answer or compiled loop.

Against FirstStep 0.2.0 the gain in total time on the Mac was 2.80 times on each pass. In Debian it was 6.96 and 5.04 times. All twelve programs improved twice on Mac, eleven in Debian. On the Mac the call by itself improved by factors of 15.17 and 12.50. The import cost about nine tenths of a millisecond, limiting the benefit users could see. Even with unrelated bytes at the two ends, eleven of the twelve programs improved twice over the previous release in both environments.

The better ready Python function took about 24 times as long in total on Mac and 74 to 105 times as long in Debian. Nine of the twelve individual comparisons exceeded tenfold twice on each system. The standalone command beat dedicated prebuilt unchecked C on all twelve twice in Debian. Only five wins repeated on Mac. Both systems ran on the same Apple Silicon computer.

Then we changed one bit of a byte inside the repeated area. That one change stopped the repeated-block proof on every program. On the first Mac pass the extra search coincided with about six percent more total time than 0.2.0. The second pass went the other way. Uniform pseudorandom data gave no repeat shortcuts either. At 64 bytes the module lost every comparison with ready Python.

The 8,640 timings show that a program can discover and verify useful input structure on its very first call. They also put a sharp limit on the result. Twelve different programs shared one constructed word per pass. The next question is whether several stretches with different repeating patterns can be recognized separately and connected through the exact state reached at each break.

[Results and all comparisons](RESULTS.md) · [Proof and worked example](README.md) · [Original criteria](PLAN.md)
