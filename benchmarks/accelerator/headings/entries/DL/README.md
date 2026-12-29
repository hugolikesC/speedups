# Searching for heading markers

The scanner jumps to the first hash. A document without one needs no further work. It checks for backticks and tildes before searching for triples, then keeps the next position of each marker. Each search advances only when the scanner passes its previous match.

A fence before the next hash takes priority. The scanner searches for the entire opening run, so a shorter run cannot close it. It checks indentation and rejects closing lines with anything beyond extra matching marks, spaces and tabs. An unclosed fence hides the remaining headings.

Outside fences, only the first hash on a line can start a heading. The scanner checks its margin, counts up to six marks and slices the title directly. Only a line feed ends a line. A carriage return stays in the title and prevents a fence from closing.

Pages full of link fragments or inline triples can spend substantial work rejecting markers. The scanner implements the supplied subset of Markdown.
