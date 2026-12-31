# Reading signed zeros in counter exports

Two counters export rows of four signed readings. An idle run leaves both tables empty. A formatter that retains a sign after rounding may write negative zero. The paired document puts both spellings of zero in every column. The spaced document combines escaped table names, legal whitespace and readings at both limits.

The full export fills both tables with 16,384 rows each. Adding one digit to its final negative zero makes the entire document invalid. Smaller examples isolate a doubled zero and a padded negative one. A negative integer with 513 digits tests range checking after successful JSON decoding.

The checker compares every decoded field with its expected integer. For each syntax failure, replacing only the offending number restores a valid document.
