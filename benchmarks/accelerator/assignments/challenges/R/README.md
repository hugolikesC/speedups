# Negative factors in affine assignment blocks

The eight examples in `stress.py` pair assignment text and variable order with hand-derived coefficient rows. The last entry of each row is its offset.

Refund and packing put negative factors on either side of a product and subtract negative terms. Rotation changes three variables simultaneously in a different order from the matrix. Rebate overwrites a rate and clears a row with a zero factor. Cancellation combines two products of magnitude 10²⁴ to obtain a multiplier of −1. Prefixes distinguishes similar identifiers. Precedence tests compound factors. Cascade rotates ten inputs, propagates alternating signs and finishes with a simultaneous update.

Run `python3 -IBS -bb check.py`. A restricted syntax walker computes scalar values without running source text. Every product has a constant factor, so zero and the standard basis determine every affine row. Another 32 signed vectors check each block.
