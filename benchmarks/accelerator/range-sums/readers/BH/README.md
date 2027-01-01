# Reading range totals with two levels of precedence

The reader assumes the supplied grammar has already been checked. Required spaces around each loop keyword let it split clauses without breaking identifiers such as `begin2`. Each bound starts with a zero offset and one zero coefficient per earlier index. Adding each term to its own slot preserves repeated contributions in any order.

The expression reader pads five punctuation characters with spaces, then reads tokens once. Each group holds a completed additive prefix, its pending sign and a partial product. Multiplication extends that product. A sign or closing boundary finishes the product before combining it with the prefix. Both operations associate leftward. A minus in factor position introduces a negative literal.

The reader imports nothing and retains no state between calls. Splitting needs temporary strings proportional to input length. The checks use Python syntax trees and recover coefficients from unit vectors.
