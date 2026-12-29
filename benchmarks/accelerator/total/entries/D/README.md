# Selective grouping for two conversions

Batches below 64 items go straight through nested maps. Larger batches
sample raw keys at regular intervals and prepared keys at the start.
Sample sizes grow roughly with the square root of the batch size.
The prepared sample comes from the actual stream. Its values rejoin
the stream in order, so preparation never runs twice for a position.

At each stage two sampled duplicates justify checking the full set.
The dictionary groups equal keys when this avoids at least a quarter
of that stage's calls. Updating existing entries preserves key order.
Lookups then restore all positions. Uniform samples get a full equality check before tuple repetition.

Grouping can save expensive calls when different items share a category.
A repetitive sample followed by unique records can waste a full dictionary.
Repetition starting after a distinct prepared prefix can go unnoticed.
Extra storage is linear in the worst case.
