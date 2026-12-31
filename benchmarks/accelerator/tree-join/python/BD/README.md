# Grouped counts and weighted totals on a join tree

Process tables in reverse index order. Each subtree reports a count and a sum of weight products per key needed by its parent. Fixing a parent row makes the child choices independent. Their counts multiply, and distributivity lets their weighted sums multiply too. Apply the parent weight once and add contributions across rows. Duplicate rows contribute separately. Zero sums still have positive counts.

For larger branches, a small sample estimates which child rejects the most rows. Smaller branches use key counts. Children sharing a column intersect their maps starting with the smallest. Repeated parent keys can share one product. Factors on the outgoing key can wait until grouping, leaving at most two other columns to probe.

An unrepresentative sample can waste a filtering pass. All filtering uses exact keys. Distinct keys require dictionary space, and integer arithmetic costs grow with the size of the answers.
