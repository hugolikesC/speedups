A page without a hash cannot contain a heading. The code searches for three consecutive backticks or tildes only if the corresponding character occurs.

If neither run exists, the pattern searches directly for hashes. At each hash it looks back for the start of a line followed by zero to three spaces. This works on the first line without copying the document.

A possible fence triggers a scan in line order. The opening marker fixes the character and minimum length of a closing marker. Only spaces and tabs may follow the closing marker. A trailing carriage return prevents closure and survives in heading titles.

Inline triples can trigger the full scan. Pages dense with hashes give the first pattern little text to skip. Both patterns compile at import.
