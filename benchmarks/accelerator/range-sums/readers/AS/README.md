# Reading range totals in one expression scan

The reader splits on the space-delimited word `for`, which cannot occur inside a name. It collects bounds first. Each row starts with its constant and has one column per earlier index. Repeated terms add to the same column. A private dictionary maps parameter names to integers and loop names to indexed leaves.

Removing spaces leaves each operand delimited by characters below the digit zero in ASCII. A minus at the start of an operand belongs to its literal. The scanner extends products immediately and combines addition and subtraction from left to right only when a product ends. Parentheses save and restore both prefixes. This preserves grouping and every operation, even multiplication by zero.

The module imports nothing and keeps no cache. It assumes valid syntax. Clause splitting allocates temporary strings. The checks compare complete trees and types against an independent Python syntax reader.
