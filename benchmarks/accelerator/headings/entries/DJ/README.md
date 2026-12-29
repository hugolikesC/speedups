# Skipping fenced examples

A comment inside a code example can look exactly like a heading. After an opening fence, the scanner searches directly for the full run of backticks or tildes that opened it. Every valid closer must contain that run.

Only the first occurrence on a line can have nothing but zero to three spaces before it. If the prefix fits, the scanner checks for extra copies of the same mark followed by optional spaces or tabs. A failed check skips the rest of that line. If the fence never closes, all later headings stay hidden.

Outside examples, a pattern extracts heading levels and titles. Only the first line may need a temporary leading newline. Documents without a hash sign return immediately.

A long example with many hash comments needs no individual comment checks. An example that repeats the opening run on every line still requires a separate check for each line.
