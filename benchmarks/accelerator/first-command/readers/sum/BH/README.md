# Reading named four-column tables

The reader separates tables at the next quoted key. This works because rows contain only numbers and punctuation. An ASCII identifier may use literal characters or Unicode escapes for those characters. Short JSON escapes cannot represent identifier characters. Direct comparison with the requested names handles mixed spellings. A bit mask rejects duplicates.

Before allocating rows, the reader checks the document size, counts opening brackets inside each table and verifies that the proposed rows could fit. Each row needs at least nine bytes plus a separator between rows. The extra scan allows one allocation for at most 81,920 rows and another for the output slices. Capacity limits isolate adjacent tables, including empty ones.

Compact single-digit rows have fixed positions. Other rows use a decimal scan that bounds every prefix before another multiplication. Both paths check all separators and consume the entire table. The format requires exactly four columns and ASCII identifiers.
