# One pass per table for padded linen quotes

The solver assumes AS’s fixed expression and table order. It does not inspect the expression argument. All calculations use millionths of a cent.

For an order `(w, h, s, q)`, let `X = w + 2s` and `Y = h + 2s`. Each face or backing quote `(r, a, b, f)` costs `r(X + 2a)(Y + 2b)` per piece plus `1000000f` once per order. Expansion separates the cloth sums of `r`, `ra`, `rb` and `rab` from quantity-weighted order sums of `XY`, `Y`, `X` and one. The identity `XY = wh + 2s(w + h + 2s)` lets both fabrics share the same order pass.

Padding `(p, i, t, c)` costs `p(w − 2i)(h − 2i) + 2000t(w + h) + 1000000c` per piece. Collect its coefficients of `wh`, `w + h` and one.

Each layer total repeats for every choice from both other layers. This preserves duplicate quotes and signed cancellation. Changing the pricing rules requires a new derivation.
