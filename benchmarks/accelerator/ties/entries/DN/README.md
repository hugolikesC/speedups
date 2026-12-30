# Two stable passes and a bounded heap

A full ranking copies the row references into one list. Sorting by secondary key first lets the stable primary sort preserve secondary order within each group. Complete ties retain input order. Each pass releases its keys before the next, avoiding a key pair per row.

For one result, only primary ties need secondary keys. For larger limits up to one eighth of the input, a heap keeps the best entries by both keys and original position. The worst retained entry sits at the root. A later equal pair cannot displace it.

The cutoff is a heuristic. Distinct primary keys can make the secondary sort wasteful. Descending inputs can force a heap replacement on every subsequent row.
