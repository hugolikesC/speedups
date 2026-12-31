# Carrying a coefficient row in one integer

The reader assigns each input name a distinct power of 2³², highest power first. The units position holds the offset. Adding or subtracting these integers combines entire coefficient rows. Every allowed product has a constant operand, so multiplication scales a row. These identities hold exactly even if a large intermediate coefficient crosses several word boundaries before cancellation.

A small stack handles parentheses and gives products priority over sums. Each parallel assignment collects its new rows before replacing any old ones. Later lines read those replacements. The reader never runs source text.

At the end, adding 2³¹ in every word puts each signed coefficient into the unsigned range without overflow because the promised magnitudes are at most one million. Flipping each high bit allows ordinary signed unpacking in name order.

The method relies on the supplied affine grammar and coefficient bounds. It does not validate those promises or support products of two variable expressions.
