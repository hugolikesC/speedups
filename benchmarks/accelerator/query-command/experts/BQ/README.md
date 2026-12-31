# Counting ordered link pairs by directory

For matching directory IDs in field zero, multiply incoming counts from left field three by outgoing counts from right field two. Distributing multiplication over addition lets each row use the sum of matching weights. Duplicate rows retain their multiplicity. A self join includes each row paired with itself.

Group the shorter input, keeping the field roles fixed. One active key needs just two totals. Closely spaced keys use an offset array and sparse keys use a map. Expected work is linear in both input lengths combined. Auxiliary space grows at most linearly with the shorter length.

The grouped side's absolute weight sum M cannot exceed 16,384,000,000. Each lookup product has magnitude at most one million times M. Choose blocks whose entire absolute sum fits a signed 64-bit integer. Add block totals with arbitrary precision. The single-key path also uses arbitrary precision for multiplication.
