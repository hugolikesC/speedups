# Stable ranking by primary value and input position

Pair each primary value with its row number. A stable sort by value leaves tied positions in increasing order. This lets a binary search find the end of a long tie without comparing payloads.

Walk the groups that reach the requested prefix. Singletons need no secondary key. Compare pairs directly and sort larger groups stably by their secondary values. When just one place remains, take the first minimum across the entire group. A late row can still win that last place.

The position table takes linear space. Even a small positive limit can require sorting all primary values. Large groups with cheap secondary keys can leave little work to save while adding a second sorting pass.
