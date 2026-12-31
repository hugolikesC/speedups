# Names and operands inside price formulas

Each example parses as Python. The packing tariff uses its deepest rate at positions zero, four and six. In `underscore`, the name starts with an underscore. In `builtin`, it shadows `abs`. The `missing` case omits the rate from the parameter dictionary and `boolean` supplies a truth value where a plain integer is required. Setting `rate_2` to two gives a total of 740.

The rebate applies at position three, the only zero of the inner square. The inner false branch therefore never runs but still needs validation. The `negated` case negates a parameter, `power` uses exponentiation, `division` uses floor division and `oversize` exceeds the literal limit by one. The corrected branch multiplies `unit` by itself. The six prices sum to 847.
