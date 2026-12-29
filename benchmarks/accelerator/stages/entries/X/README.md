# Locating line segments in a drawing atlas

A plan viewer stores a 100 by 100 grid of section previews in a single array. The plan numbers rows upward from the bottom. The preview array starts at the top left and runs left to right across each row. Both systems use zero-based coordinates.

Each ASCII record contains a four-digit section label, a drawing number and a segment number separated by slashes. The first two digits give the plan row and the next two give the column. For example, `0712/10045/0031` identifies segment 31 in drawing 10045. Its section label is `0712`. Row 7 becomes row 92 in the viewer, so column 12 lands at array index 9212.

The generator cycles through consecutive section labels starting at a drawing-specific offset and wrapping at 10000. A cycle has at most 8192 labels, so each position within the cycle gets a different label. Segment numbers distinguish records even when their labels match.

## Computing the index

The direct calculation preserves the label as text, parses the two coordinates, then returns 100 times the reversed row plus the column. A batch with many segments in the same section could share the parsing and arithmetic by looking up the result for that label.

The handwritten batch operation uses a property of this grid. Subtracting a two-digit row from 99 replaces each digit with its complement to nine. The function builds three small tables indexed by the ASCII bytes. The first two give the reversed row digits weighted by 1000 and 100. The third gives the column tens contribution with the ASCII offset of the last digit already subtracted. Adding the final byte completes the index.

This calculation works even when every section differs. It requires the fixed-width decimal prefix and the specified grid dimensions. The setup can dominate a short batch, and a caller that already has section text may prefer to reuse it.
