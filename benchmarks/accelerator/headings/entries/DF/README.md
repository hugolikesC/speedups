# Check the edges of a heading

After each newline the matcher checks just one character before trying indentation and marker rules. A space, hash, backtick or tilde can start a match. The matcher consumes spaces and tabs after the marker before copying the title. For a heading like “## Getting started”, the captured text can go straight into the index after a check of its final character.

Only a trailing space, tab or hash can require further trimming. A hash attached to a word survives, as in “C#”. A separate closing run disappears. The same rule for spaces and tabs makes an empty fence tail sufficient to test for a possible close. The closing marker must still match the opening character and be at least as long.

The matcher still copies the document to add a leading newline and collects candidate lines inside fences. Pages full of indented code may leave little work for the first character check to skip.
