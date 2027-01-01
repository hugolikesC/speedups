# Reading nested range sums without imports

This reader assumes valid ASCII input in the specified grammar. Required spaces around each `for` distinguish loop boundaries from names such as `before1`. Each stop is a sum of terms. Integers and substituted parameters add to the offset. Each earlier index contributes its multiplier to one column, so repeated terms accumulate. A single outer term needs only a lookup or decimal conversion.

Bare identifiers and unsigned literals bypass tokenization. Otherwise each open group saves the pending sum, sign and product. Multiplication joins factors from the left before addition or subtraction closes the term. A completed group becomes one factor in its parent. This preserves the tree even for zero products.

String replacements allocate temporary text. The reader imports nothing and retains no cache. Run `python3 -IBS -bb check.py` to compare 492 examples with an independent syntax tree reader.
