# Follow-up on timestamp resolution

The first two single-call passes gave 886 zero durations across the three job types. The smallest positive tick was 41 nanoseconds. Three method-by-input medians were zero. A zero means that the clock did not advance between reads, so individual ratios with that denominator are undefined. Keep all observations in the [original records](measurements). The sums used for the initial selection were strictly positive.

Retain the choices made on the first pass under the original [arithmetic](PLAN.md) and [structure](WHOLE.md) rules, AA for the polynomial reader, CO for switching prices and BD for the structure. For an additional precision check, keep the same inputs and ordering in seven shuffled blocks per pass. In each block, measure 64 invocations together, with no cached answer or solution, then divide by 64. Each call gets a fresh copy of its input outside the interval where applicable. Save and check every result after timing. This includes the cost of storing a returned result. The same data may be hot in the processor. These repeated-call times answer a different question from first-launch performance.

Keep the full rankings and both sets of observations even if the leader changes. Report selected-to-best time on both rounds and all losses in rank. Keep timing calculations separate from the upcoming command comparison.
