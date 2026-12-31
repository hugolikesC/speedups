# Summing cabinet schedules by phase

A calendar occupies consecutive states. Its last successor names the first phase. Probing the possible period ends distinguishes 24, 48, 168 and 336 intervals. A smaller standalone calendar uses its full length.

For a dense batch, one prefix sum covers all departure charges. Add the requested steps to the starting phase and divide by the period. The quotient counts wraps and the remainder selects the destination. Whole-period charges plus the difference of the two prefixes give the exact signed total.

A temporary hold runs backward at one rate for at most eight departures. Short walks stay in the countdown. Longer walks use the reentry phase with time and charge adjusted for the hold.

Sparse batches find each calendar base from the minimum successor within 336 positions and build prefixes on demand. These shortcuts depend on the supplied numbering and hold layout. Work and space are linear in states plus queries.
