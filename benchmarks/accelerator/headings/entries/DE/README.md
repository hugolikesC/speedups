# Finding headings by their first hash

A page without a hash has an empty index. If neither three backticks nor three tildes appear together, the scanner searches the entire page. It jumps to the first hash on each line that contains one, checks for up to three leading spaces and accepts one to six hashes followed by a space, tab or line end. A later hash cannot start a heading because the first one already breaks the indentation.

Otherwise, two forward searches locate possible fences in order. A fence closes only with the same character repeated at least as many times, followed only by spaces or tabs. An unfinished fence hides the rest of the page. The same heading scanner handles every visible span.

The searches take linear work and require no regular expression setup. Inline links and fence markers can trigger many checks. Only line feeds separate lines. A carriage return can survive in a title or prevent a fence from closing.
