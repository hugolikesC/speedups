# When every parent has a match

A child table can match every parent and still change both the count and the weighted total. Even a constant join key can bring several copies of the same row. Opposite weights cancel while those copies still count.

Two examples keep the same frequencies in each root column and swap which keys appear together. The surviving rows then get different numbers of matches from a fully covered branch. Other examples check that a condition on one branch leaves unrelated descendants alone, that an orphan cannot supply a missing match and that duplicate choices multiply across branches.
