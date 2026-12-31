# Reading four integers and their delimiters

The cursor reads each integer together with its required comma or closing bracket. A single digit next to its delimiter takes a short path. Longer fields accept an adjacent minus sign and up to seven magnitude digits. Requiring punctuation after zero rejects leading zeros while preserving negative zero. Seven digits fit even in a signed 32-bit integer. The magnitude limit is checked before storing a field.

Empty tables and single rows need no counting pass. For larger tables the reader counts remaining opening brackets up to the next key or input end. It checks the row limit and minimum encoded length before allocating. Every row still passes the full grammar check.

Decoded key bytes are compared directly with at most five expected ASCII identifiers. Filling each result slot once preserves caller order and rejects escaped duplicates. The parser requires the complete input and leaves both arguments untouched.
