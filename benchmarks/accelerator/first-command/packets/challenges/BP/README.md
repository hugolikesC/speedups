# Short batches with misplaced boundaries

Four valid inputs cover LF and CRLF, each with and without a final line break. Two combine all four operations. They exercise duplicate join rows, repeated walk queries, opposite affine updates, a full rotation of sixteen fields and a large triangular sum. The shorter inputs cover an empty query list, zero steps and a scalar update that reverses itself.

Three invalid inputs preserve the total number of integers while shifting a boundary between adjacent matrix rows, walk queries or table rows. Flattening before validation would hide the error. A fourth adds an extra field to the request itself. Two failures occur after two valid lines, whose answers must also be withheld.

The checker counts ordered triples for the triangular sum, detects repeated states for long runs and verifies that correcting each malformed boundary restores a valid request.
