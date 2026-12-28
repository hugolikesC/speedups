# Count both edges of a periodic window together

A camera pulse, a sampling gate and a recurring time slot can all ask how many equally spaced instants lie in a periodic interval. The submitted method subtracts two sums of rounded lines. The challenger counts the interval in one descent, including wraparound and exact boundary hits.

After subtracting the opening, the pulse is `[0, w)` in each period of length m. Remove whole orbits, choosing the shorter of a partial orbit and its missing suffix. Reverse the remaining samples if needed so the step d is at most half of m. A zero step requires only one comparison.

A complete pulse contains `w // d` samples plus one if the first sample on or after its opening lies less than `w % d` units from it. Those offsets advance by `-m` modulo d. This gives a smaller instance of the same problem. Correct the first and last partial pulses separately. The modulus at least halves each round.

For example, take 1,596 samples with step 610, period 1,597, initial phase and opening zero, and width 799. A full orbit visits every phase once. The omitted phase is 987, outside the pulse. There are 799 hits. One orbit calculation covers both edges.

**The strongest limitation is proximity to a full period in the other applications.** The challenger sums a single rounded line by counting the rows reaching each level. For positive residual slope r and starting numerator b, a reached level j contributes `n + (b - j*m) // r`. These corrections form another rounded line. The method skips complete periods when the entire orbit closes. With 1,596 file versions growing by 610 bytes from zero and 1,597-byte blocks, it takes seven reductions to reach one term. The submitted method subtracts just one term from a full period. Both return 487,578 allocated blocks and 1,274,406 slack bytes.

Both approaches already use logarithmically many reductions for long irregular schedules. Combining interval edges offers no inherent advantage for a single line. For short fades even a few divisions can dominate. These algorithms need explicit schedule parameters and return aggregates. Producing each sample still requires linear output.

Run `python3 -B -bb check.py path/to/trial.py` with a trusted submission. The checks compare complete typed answers with literal replay and cross-check large examples against the other logarithmic implementation. No elapsed times are inferred.
