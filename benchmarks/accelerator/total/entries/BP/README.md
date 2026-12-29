# Fold cycles and gather scattered repeats

At each stage, look for up to four recurrences of the first key.
Check both ends, then verify the entire proposed cycle by value.
For a match, transform one block and repeat its answers, including
any partial final block. Distinct inputs can still yield a cycle after
preparation.

Without a verified cycle, sample both ends and spaced positions.
Little evidence of repetition favors direct mapping. For a few common
keys, transform the sample's distinct keys and use itemgetter to gather
answers in order. A missing key triggers one scan for all unseen keys
and one retry. A broader sample with repeats gets a complete dictionary
immediately.

An alternating sequence with a single unsampled exception near the end
can defeat both the cycle check and the first gather. For cheap callbacks,
those extra passes can outweigh the saved calls.
