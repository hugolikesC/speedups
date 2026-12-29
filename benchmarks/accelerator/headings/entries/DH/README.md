# Finding headings from the marker end

A built-in string search jumps to a hash, three backticks or three tildes. A short look back checks for a newline and up to three spaces. The first line gets a separate check so the scanner can work directly on the original page. After the first hit for a given marker on a line, the search skips to the next line. Any later hit would have a character other than a space before it.

Two searches collect fence positions in two ordered runs. Sorting puts them in reading order. A closing fence must match the opening character, reach at least the opening length and leave only spaces or tabs. If no closer qualifies, the remaining text stays hidden.

The scanner looks for headings only in exposed text. It stores a pair of offsets for each possible fence. Pages full of link fragments can still require a hash check on nearly every line.
