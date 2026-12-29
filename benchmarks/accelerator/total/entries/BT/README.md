# Finding distant repeats before indexing

Tiny batches run directly. Otherwise each stage samples both ends and
regular positions between them. The sampled prefix length bounds the
largest gap, roughly the square root of the sequence length. For
any positive shift d within the sequence, take the first sampled position
j at least d. Then j minus d lies in that prefix. Every exact period
therefore forces a sample match.

Distinct samples take the direct path. On a match, the opening key's
first return can suggest a period. Only full overlap equality permits
processing one period and copying answer references through a partial
tail. Other sampled duplicates use an ordered dictionary and bulk lookup.
Prepared positions are restored before raw positions.

Distant repeats can avoid allocating large immutable answers twice.
Scattered repeats can escape sampling. Two equal initial keys followed
by unique keys can build a nearly full dictionary to save one cheap call.
