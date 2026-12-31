# Moving a query past one row

A batch can reuse an answer for identical requests. A one-step change to either boundary can invalidate that answer, even when the rows between the endpoints look identical.

Each group starts with a rectangle containing a corner row. Trim one position to remove it. Narrow the key interval by one to exclude its key. Restoring the position now changes nothing. Restoring the key interval returns the original answer. Empty and reversed requests interrupt the sequence.

For example, removing a zero-weight row changes the count alone. In sorted cases a key limit comes from a row just outside the window. Two larger cases separate each group across the batch, using distinct keys in one and recurring keys in the other.
