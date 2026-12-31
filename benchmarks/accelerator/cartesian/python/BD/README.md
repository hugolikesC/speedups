# Sharing row products across polynomial moments

Expand the expression into monomials and add the coefficients of like terms. A binary expression with 127 nodes has at most 64 leaves. Giving each column exponent seven bits lets multiplication add packed exponent vectors without carries.

Eliminate one table at a time. For each distinct local monomial, its moment is the sum of its values over physical rows. The constant moment is the row count, so unused tables and duplicates retain their multiplicity. Row choices are independent across tables. Within a table, every product uses fields from the same row. Distributivity therefore permits replacing each local monomial by its moment and collecting equal remaining terms.

A single moment uses a direct scan. Multiple moments share powers and product prefixes in one pass, reusing a scratch array across rows. Only the current table needs a product plan. Expansion and planning can dominate tiny inputs. Many distinct terms with little shared structure still require separate additions on every row, potentially with large integers.
