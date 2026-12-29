# Replaying periods across two maps

Distinct record numbers may decode to repeating category codes. Each stage counts a key one quarter into its tuple and checks for adjacent repeats at either end if that key occurs once. A gap between matches suggests a period. A complete shifted comparison must confirm it before the algorithm repeats answers, including any partial final cycle. A unique prefix can precede the cycle.

Irregular repeats can instead use an insertion-ordered dictionary. Its keys select the work and its values hold the answers. The algorithm expands the second stage before restoring input order. All storage is local and at most linear.

Consider 100 distinct records whose codes alternate except for a single different code at index 25. The sampled code occurs once and neither end repeats. The method misses the reuse and pays for scanning and storing the prepared tuple.
