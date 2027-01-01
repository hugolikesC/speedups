# Reading a range sum without parser imports

The grammar requires spaces on both sides of each for keyword. Splitting there keeps identifiers such as formal and range_for intact. Stops contain only sums of simple terms, so the reader adds each contribution directly to its row. A private copy of the parameters gains an index leaf after each clause. Repeated references accumulate in the same column.

String replacements separate punctuation in the summand. At an operand position a minus introduces a negative literal. Each group remembers the accumulated sum, its pending operator and any unfinished product. Completing products before additions preserves precedence. Folding equal priorities from the left preserves subtraction order. Closing a group feeds its whole tree to the enclosing operation.

The reader trusts the supplied grammar. It trades several short string passes and temporary tokens for an import-free module. It keeps no plans between calls.
