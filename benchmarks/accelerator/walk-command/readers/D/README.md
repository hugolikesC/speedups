# Reading a workflow without a JSON tree

The reader scans the original bytes without modifying them. Eight successor indices and four query pairs fit in local arrays. Short lists need no sizing pass. When a list grows, the reader counts remaining commas for successors or opening brackets for queries. It checks the count and minimum space required before allocating the final slice and copying the prefix. The successor count determines the cost allocation.

Counts alone never establish validity. The reader checks each token, delimiter, index and list length. It skips only JSON whitespace. Zero and negative zero end immediately, so another digit fails the delimiter check. A bounded scan accepts up to 16 digits. Even a rejected 17-digit magnitude fits in a signed 64-bit integer. Narrowing follows range checks.

Work is linear in input bytes. This parser accepts only the three specified arrays within 16 MiB. Malformed input yields no partial results.
