# Reading range sums with one spacing pass

The reader assumes valid input. It marks each space-delimited `for` before removing spaces. An extra closing parenthesis at every split completes the expression and gives all range clauses identical endings. Inside a clause, the opening parenthesis uniquely identifies the end of `inrange` even when a name contains that sequence.

A private copy of the parameters acquires one variable leaf after each bound. Each term adds to the offset or the column for its earlier index. Repeated terms accumulate.

The expression scanner keeps a pending product and a pending addition or subtraction. Products finish first. Equal-precedence operators fold from the left. Parentheses save and restore these operands. Zero is a valid operand throughout.

The module has no imports or shared plans. Temporary strings cost space proportional to input length. Scanning relies on the narrow ASCII grammar and supplies no validation for other Python syntax.
