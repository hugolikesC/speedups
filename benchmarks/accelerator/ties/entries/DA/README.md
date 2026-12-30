# Ranking an ordered prefix

Read the requested prefix once, saving primary keys and marking runs of equal values. If the keys rise strictly and every later key is larger, return the original slice without calling the secondary function.

For an ordered prefix of length k ending at key p, at least k rows already have keys at most p. Discard later rows above p. Include every later tie at p before sorting the final group and cutting it to fit.

A decrease inside the prefix or a later key below p triggers a stable sort of retained indices by primary key. Stable secondary sorts preserve input order on complete ties.

Disordered inputs with cheap keys can make the extra bookkeeping costly. Storage can grow linearly with the input.
