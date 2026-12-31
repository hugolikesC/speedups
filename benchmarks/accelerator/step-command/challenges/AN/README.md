# Four links between five counters

The controls compute each answer directly from the starting counters.
Let C(t,k) count choices of k ticks among t.

* In `onset`, every link reads the previous state. A contribution needs
  k distinct ticks to cross k links, giving weight C(t,k). The constant
  reaches the fifth field on tick five. That field then equals 56.
* In `relay`, four successive updates form a prefix sum. After q sweeps
  a contribution crossing k links for k ≥ 1 has weight C(q+k−1,k)
  because it can cross several links per sweep. A partial sweep sums
  only the leading fields. The last field stays at 8 on tick seven.
* `ceiling` uses simultaneous updates and a constant first increment.
  `floor` uses forward sweeps. Choosing starting values by successive
  division by the descending binomial weights puts the last fields
  exactly at 2⁶³−1 and −2⁶³. All other fields fit signed 64-bit integers.
* `backfill` visits links in reverse. Use C(q,k) times the product of
  the crossed weights. Updated rows in the tail use q+1 sweeps.
* `centered` subtracts a fixed center, applies the simultaneous chain
  and reverses the sign every third tick before restoring the center.
* `ring` rotates sixteen slots. Each deposit moves one slot per remaining
  tick, so full revolutions add a fixed vector.
* `rollback` undoes four transfers in reverse order. Only the still
  active transfers contribute, even after many complete periods.

The checker compares short prefixes with literal steps and complete
answers with binary matrix powers. It bounds each dot product by the
sum of its absolute terms. The largest final magnitude takes 236 bits.
