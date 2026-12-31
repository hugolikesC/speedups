# Reading a short integer sum

The reader expects a valid single-line ASCII sum comprehension with one
to eight loops, distinct identifiers and ordinary spaces. Each optional
comparison links the new row to an earlier row. Unfiltered loops get
the independent edge. Inputs must already meet the grammar and size
limits. This reader does not validate arbitrary Python.

Every loop places the keyword `in` between two identifiers, with spaces
on both sides. Splitting there isolates the row bindings even when
identifiers contain keyword fragments. The reader records tables in
loop order and reverses comparisons when the newer row appears first.

One forward scan of the compact arithmetic builds field references and
signed integer leaves. A pending product binds before addition or
subtraction. Equal priorities reduce left to right. Only parentheses
save an extra frame. No arithmetic is simplified. Parsing takes linear
space and expected linear work in the line length, with no saved state.
