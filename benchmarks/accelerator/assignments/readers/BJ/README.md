# Reading affine assignments as packed rows

The reader separates arithmetic tokens with string operations. It keeps a running sum and a signed product, saving both on a stack for parentheses. This gives multiplication higher precedence than addition and subtraction. A simultaneous assignment reads every new value before replacing any old one.

Let B be 2³². For d inputs the reader substitutes Bᵈ through B for the original names, leaving the units position for constants. Every legal product has a constant factor. Consequently each assignment preserves the representation of an affine row as a single integer. Python integer arithmetic keeps the exact result even if intermediate coefficients span several positions.

The final coefficients have magnitude at most one million. Adding B/2 in every position therefore yields ordinary unsigned digits without carries. Flipping each sign bit gives signed 32-bit entries for unpacking. The method relies on the stated coefficient bounds and affine grammar. It stores no plans between calls.
