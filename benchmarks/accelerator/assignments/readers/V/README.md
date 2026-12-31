# Reading affine assignments with packed integer rows

The reader separates assignment targets and values, then scans each expression with a running sum and signed product. Parentheses save these two accumulators on a stack. Flags track variable occurrences so multiplication requires a constant operand. All values on one line are ready before any target changes. The next line sees the updated bindings.

Each row occupies one Python integer in base 2²¹. The constant goes first, followed by coefficients in the supplied variable order. Adding rows, subtracting rows and scaling by an integer preserve this representation. Python retains all intermediate bits, so oversized terms can cancel exactly.

Every final coefficient and offset has magnitude at most one million, below half the base. Each signed digit is therefore unique. Adding half the base before extracting a digit also handles negative coefficients. The reader moves the constant to the last output column. This approach assumes the stated input bounds and grammar. It never executes the text.
