# Repeated prefixes in schedule files

A writer can repeat a matrix for many phases and change only the last offset. The shortest input uses one zero state and one phase. A second input repeats negative zeros until the final offset changes to minus one, then spells zero ticks with a minus sign.

The compact large file uses sixteen phases of sixteen rows. Every row starts with the same sixteen signed entries. Only the final offset distinguishes phases. A second large file reduces the tick count by one and spreads legal whitespace between tokens and before the document to reach exactly 128 KiB.

Four edits remove the final bracket, insert a leading zero, extend the tick count to 256 digits or shorten the final row. The checker verifies syntax with the standard JSON decoder, then checks exact types, dimensions, bounds and values.
