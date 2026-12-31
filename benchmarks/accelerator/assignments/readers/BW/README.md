# Reading affine steps with one integer per binding

The reader represents an affine expression as a single Python integer in base 2²¹. The units place represents the constant. Each input starts as a distinct higher power of the base, in the order supplied by the caller.

Addition and subtraction preserve this representation. Every permitted multiplication has a constant operand, so the product scales every coefficient. Integer arithmetic stays exact even when intermediate coefficients cross digit boundaries and later cancel. Decoding happens only at the end.

Adding 2²⁰ to every coefficient puts each permitted signed value between zero and 2²¹ minus one. The reader can then extract each digit independently, remove the bias and place the constant last.

A stack handles parentheses and delays addition until a product is complete. Parallel assignments collect all new bindings before writing. Each call starts fresh. The method assumes the specified grammar and coefficient limits. Nonlinear products or larger final coefficients can mix adjacent positions.
