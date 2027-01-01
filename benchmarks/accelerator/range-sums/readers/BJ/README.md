# Reading range sums without parser imports

The reader assumes valid inputs with spaces around each loop keyword. Splitting at a space-delimited for leaves identifiers containing those letters intact. Each stop ends at its first closing parenthesis because bounds have no groups. A local dictionary holds parameter integers and tagged index leaves. A single bound name or number fills its row directly. For sums, each term contributes to the offset or to its earlier index column, including repeated terms.

A lone expression leaf bypasses tokenization even inside parentheses. Other expressions take several short string passes. The reader accumulates products before combining additions and subtractions from left to right. Parentheses save and restore those pending operations. A minus in operand position introduces a literal. No expression operations are simplified.

This approach trades temporary strings for a module with no imports or cached plans. It relies on the supplied grammar and does no general syntax validation.
