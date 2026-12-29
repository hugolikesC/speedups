# Choosing where to look for headings

The last hash sets a boundary. Its line can still contain a title, but nothing below that line can change the index. A document without a hash needs no further work.

An opening fence needs at least three backticks or three tildes. If neither run occurs before the last hash, the search jumps directly to hashes. At each one it checks whether the line starts there or up to three spaces earlier.

A possible fence switches the search to line starts. The opening run sets the character and minimum width for a closing run. Only spaces and tabs may follow a closing run. A carriage return keeps the fence open.

The preliminary searches make a fixed number of passes. Failed heading checks have bounded width, and successful matches consume their lines. Work and temporary storage are linear. Both expressions cost time to compile. Even an inline triple can trigger the fence scan, which may copy the text and collect titles that the scan later discards.
