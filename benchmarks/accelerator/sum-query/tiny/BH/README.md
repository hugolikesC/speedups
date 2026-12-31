# Exact sums for small tables

The solver expects at most 128 rows per table and 4,096 possible selections before filtering. It checks a single selection directly. A constant needs only a count of matches. For two independent tables, a product of separate column sums gives the total of all pairwise products.

For filtered products, each child sends its matching weight sum to each parent row. Equal keys retain all duplicates. Ordered comparisons use sorted keys and prefix sums. Factors from the same row stay together before aggregation. Addition and subtraction can combine separate totals.

For more complicated expressions, the solver prunes failed branches and stores matching row references in parallel lists. This can cost more than a direct loop on very short inputs. Dense matches increase temporary storage, and repeated equality counts can scan a list many times.
