# Reading a bounded integer schedule

The cursor consumes each integer with its following delimiter. A compact matrix entry can take a two-byte path when a single digit precedes the expected comma or closing bracket. Other entries use the decimal reader. It keeps the sign separate, accepts negative zero and stops after a leading zero. Checking every digit against the field limit keeps the next multiplication within signed 64-bit range.

The state fits a local array of sixteen integers. For row width w, a matrix needs at least 2w² − 1 bytes and has w opening brackets. Short inputs can rule out a second matrix by length alone. Otherwise the reader counts opening brackets to size the output. The cursor independently verifies every row and separator.

Numbers, row headers and matrix headers occupy three bounded backing arrays. Slice capacities isolate adjacent results. Parsing takes linear time and accepts only this integer array format within 128 KiB.
