# Replaying periodic suffixes in a two-stage map

At each stage, the algorithm samples both ends and a sparse grid. Distinct
samples favor direct mapping. Repeats trigger a search for a period using
the first two occurrences of the final key. Every skipped key must equal
the key one period earlier. This makes repeating a block of answers exact,
including a partial last cycle.

If reuse appears concentrated near one end, the algorithm maps the other
half directly and reconsiders only the repetitive half. Irregular repeats
can use an ordered dictionary and bulk lookup. The second stage can share
answers even when every raw key differs. Temporary space is linear.
Sampling and copying can outweigh cheap callbacks.

In a 1,024-item counterexample, positions 0 through 31, 992 through 1,023
and all multiples of 32 carry their own indices. Every other key is -1.
With identity preparation both stages miss every repeat.
