# Reuse across consecutive prepared keys

Small batches go straight through both maps. A sample from both ends of a larger batch decides whether to group raw inputs. When grouping, dictionary insertion order aligns distinct inputs with their answers. Looking up each original input restores repetitions and order.

The prepared prefix rejoins the stream, so sampling never repeats a callback. Mostly distinct keys continue directly. For long runs, `groupby` compares adjacent keys as preparation proceeds. Only changes of key require consulting the dictionary of earlier runs. Scattered repeats use a dictionary and an ordered lookup pass.

This suits distinct records that produce the same expensive final calculation. It requires pure total callbacks and one primitive key type per stage. Temporary space is linear.

A constant prefix followed by entirely distinct keys can trigger grouping, a temporary list per singleton and a growing dictionary without further reuse.
