# Compressing repeated join keys in a table tree

Process children before parents. Keep each row's key for its parent and the distinct columns its children use. At the root, substitute the group label for the parent key. Rows with identical retained values admit the same choices below them. Store their count and weight sum. If a sample suggests frequent repetition, count identical combinations of retained values and weights first.

Children sharing a column must agree on its value. Intersect their summaries. For each matching value, independent branches multiply their counts and multiply their weight sums by distributivity. Alternative rows add both quantities. Positive counts preserve groups even when weights cancel.

Every match uses one row per table. Factor out constant table weights and track only counts if all tables have constant weights or one has only zeros.

Mostly distinct keys require extra dictionary storage. An unrepresentative sample can add a counting pass. Root labels still need sorting.

Run `python3 -IBS -bb check.py`.
