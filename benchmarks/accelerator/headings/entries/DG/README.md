# Capture the title once

A single compiled pattern searches for a newline followed by a possible heading or fence. Only a space, a hash, a backtick or a tilde at the start of the document can make a first line relevant. Only those documents need a leading newline. A document without a hash returns immediately.

For a heading, the pattern leaves leading and trailing spaces and tabs outside the captured title. This saves a second title string when trimming would change it. A final hash still needs a check because the hash in C# belongs to the title. A carriage return also stays in the title.

For a fence, one character after any spaces and tabs is enough to disqualify a closing line. The opening run determines which character and minimum length can close it.

The scan grows linearly with the text. It still collects all matches, including apparent headings inside fences, before building the result. Long fenced examples can therefore use extra memory.
