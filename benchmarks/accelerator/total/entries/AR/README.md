# Finding long cycles with a sparse sample

At each stage, take a prefix whose length is the integer square root of the key count. Sample at that stride and include the last position. Every gap length occurs. For gap d, subtract d from the first sampled position at or beyond d to land in the prefix.

After a match, the first recurrence of the initial key suggests a period. Repeating the answers requires verifying the entire overlap of at least one stride. Otherwise a dictionary groups keys when at least a quarter of positions repeat. Tiny jobs use direct mapping.

Distinct keys avoid full tables, though the prepared tuple costs space. Sampling can miss heavy reuse. In 400 keys, assign distinct values to positions 0 through 19, later multiples of 20 and position 399. The remaining 360 keys could all share one unseen value.
