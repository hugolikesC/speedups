# Rank by primary groups

Each primary key gets a list of rows in input order. If the smallest key supplies the whole answer, no other group needs sorting. Otherwise its list becomes the output buffer.

Groups follow ascending primary keys. Stable sorting by secondary key preserves ties within each group. A singleton needs no secondary key. For short prefixes, a heap supplies the next primary keys or selects rows from the final group when the square of the remaining count is smaller than the number of candidates. For one final row, a scan takes the first minimum.

Storage grows linearly. Mostly distinct primary keys require many small lists, and frequent hash collisions can make grouping quadratic.
