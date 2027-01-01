# Reading nested range sums

The reader accepts valid one-line ASCII sums. It imports nothing and retains no state between calls. It replaces the space-delimited keywords `for` and `in` with a separator before removing other spaces. Names such as `before` and `index2` stay intact. Each loop contributes a row with the constant first. Adding each term to its column handles repeated indices and leaves missing coefficients at zero.

The formula reader alternates between operands and operators. A minus at an operand position introduces a signed literal. Multiplication extends the current product immediately. Each additive operator closes that product and combines the previous terms from the left. Parentheses save unfinished work on a stack. A closed group supplies one operand.

Several linear string passes allocate temporary text to avoid loading a general tokenizer. This shortcut relies on the specified grammar and size limits. It does not validate arbitrary Python input.
