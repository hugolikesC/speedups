# Total silent PCM bytes across clip durations

For a reference lasting k intervals, each of the voice and room recordings can last from one through k intervals. Voice padding therefore runs from zero through k minus one. Each gap occurs k times because any room length is possible. The same argument applies to room padding.

Across all pairs at length k, each track needs `(k³ − k²) / 2` silent intervals. Summing cubes and squares from one through n gives `n(n² − 1)(3n + 2) / 24`. The division is exact because the numerator is 24 times an integer count. The result vanishes at n equal to zero or one.

The specialist reads n from the outer bound and both byte rates per interval from the expression. It multiplies the interval count by their sum. This fixed number of integer operations assumes independent durations, a shared grid and the supplied expression layout. Different duration restrictions require a new derivation.
