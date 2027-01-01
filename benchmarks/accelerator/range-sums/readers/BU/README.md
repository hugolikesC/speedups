# Reading range totals in one pass over the clauses

The reader imports no modules and keeps no plans. Required spaces distinguish each for keyword from letters inside a name. After removing spaces within a clause, the opening parenthesis anchors the separator between the index and its range. A bound contains no parentheses, so this split is unambiguous.

Each new index receives its position after its bound is read. Constants and parameters contribute to the offset. Repeated index terms add to the same coefficient.

The arithmetic reader shares one token iterator between nested groups. It builds products from left to right before joining them with addition or subtraction. A minus at a factor position introduces a negative literal. Only parentheses disappear from the tree.

This approach assumes the specified grammar and integer inputs. It allocates token strings and output tuples for each call and provides no general Python syntax validation.
