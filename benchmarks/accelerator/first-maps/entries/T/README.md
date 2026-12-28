# Uppercase room labels for a hotel directory

A central directory displays room codes from properties that use different capitalization conventions. For example, the north wing at hotel 0001 exports room 101 as `h0001-n-101`. The directory prints `H0001-N-101`. It preserves every digit, separator and repeated request in the original order.

The input consists of plain printable ASCII strings. Each label carries a hotel number, a compass direction and a room number. The room number starts with the floor and ends with the two-digit door number. This format needs no parsing or locale rules because only the letters change.

Each synthetic directory covers eight hotels, four wings per hotel, eight floors per wing and 32 doors per floor. The seed selects a directory and a starting position. A stride of 1093 visits every position exactly once before wrapping because it is odd and the directory size is a power of two. The fields identify distinct rooms even after capitalization.

The batch implementation passes the built-in uppercase method directly to `map` and collects the results in a tuple. On plain strings this invokes the same operation as the single-label function and avoids a Python function call per label. It builds no lookup table. Work scales with the total number of input characters. Every repeated label is converted again, so a batch dominated by duplicates could favor a table that shares converted strings.
