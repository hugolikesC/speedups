# Garden tool label import

A tool depot receives scans as printable ASCII text. Its inventory terminal expects a fixed twelve-byte record. Each label has a two-letter tool family, two digits for the depot, two for the rack and six for the tool number. The fields share a separator chosen from a space, slash or hyphen. Letter case varies and a scanner can read zero as O or one as I.

For example, `rk-o7-1i-oo2o54` becomes the ASCII bytes `RK0711002054`. Leading zeros matter. The eight family codes exclude O and I, so correcting those letters anywhere in the label is safe. A catalogue with an O or I in a family name would need separate rules for that field.

The synthetic labels walk through ten-digit references modulo ten billion. The step 1,048,579 is divisible by neither two nor five, so the walk visits every reference before repeating. In particular all 8192 labels are distinct for each seed. Reversing the case and scan substitutions recovers the digits, so these variations cannot collapse two different references.

## Batch conversion

The scalar conversion uppercases the text, removes separators, corrects the two ambiguous letters and encodes the result. The batch path joins scans with newlines and encodes the buffer once. It builds a byte translation table inside the call to combine case conversion and digit correction. The same pass deletes separators. A newline cannot occur in a label and survives translation unchanged, so splitting restores record boundaries in order.

A constant batch needs just one conversion. For larger batches, a small sample can trigger an exact count of distinct labels. If using only distinct labels would at least halve the buffer, the function packs those in first occurrence order and looks up the results for every original position. Missing repetitions in the sample changes only the work done.

Packing and splitting take temporary space proportional to the text processed. Short batches can favor scalar conversion. A repeated sample can also trigger unnecessary hashing when most labels are distinct.
