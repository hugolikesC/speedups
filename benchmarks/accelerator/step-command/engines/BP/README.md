# Advancing counters from their first three changes

Try copies the input and runs short schedules directly. For up to four fields, small steps read the entire old state from local variables. Each update uses the same snapshot.

For longer runs, sample up to three complete periods. If a period maps x to Ax + c, each displacement is A times its predecessor. Equal displacement vectors therefore have equal successors. This proves when increments stop, repeat or alternate. The same argument applies to differences of displacements, allowing an arithmetic progression to be summed exactly.

Otherwise compose the period in order and apply its binary powers. Finish with the remaining individual steps. For d fields, p steps per period and q periods, powering costs O((p + log(q + 1)) d³) work and O(d²) storage.

Checked operations retry overflowing dot products with five signed accumulators using 28-bit digits. This permits cancellation before narrowing. If powering overflows, runs through 256 ticks can retry directly. Unresolved overflow returns nil and false even when the final answer might fit.
