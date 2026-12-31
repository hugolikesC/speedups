# Reading four-column tables in requested order

The reader advances a cursor through object members, rows and four column positions. Each position requires a specific delimiter. A zero digit ends the number immediately, including after a minus sign. Checking the accumulated magnitude before multiplying keeps every intermediate at or below 1,000,009. A final check enforces the inclusive million limit.

Expected keys are ASCII identifiers. Only Unicode escapes can represent their characters indirectly. Comparing each escape with the expected character avoids building decoded strings. An occupied output slot detects duplicate keys across spellings, including empty tables. Reading exactly the requested number of distinct members rules out omissions.

A table cannot contain a quote. Counting opening brackets before the next quote gives its row count. The reader checks the cap and minimum space before allocating, then validates every token. This extra scan trades input traffic for exact allocation sizes. The fixed grammar requires no recursion.
