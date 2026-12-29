# Stop after the last possible heading

Every heading contains a hash sign. A backward search finds the last one, and the scanner keeps the rest of that line so the title stays intact. Later lines cannot add a heading. Even a closing fence there cannot change an earlier decision.

The pattern starts with a literal line feed. Only the first line might need a copy with a line feed added. Each branch starts with the character it expects, and only spaces or tabs can separate a heading marker from a title.

Opening a fence advances the same sequence of matches until a matching run at least as long ends in spaces, tabs or nothing. An unfinished fence consumes the remaining matches.

The work grows linearly with input size. A final hash near the end saves little scanning, and a long first line can still require a large copy. The scanner collects matching lines in memory, including those inside fences.
