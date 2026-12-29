# Finding a lone heading

A page without a hash cannot contain a heading. One string search settles that case without copying the page. If the first hash has a non-space character immediately to its left on the same line, that line cannot be a heading. The search skips up to four such lines at a time.

For the first remaining candidate, the parser checks indentation, counts up to six hashes and checks the separator. A backtick or tilde anywhere on a previous line triggers a scan that tracks fences, including unclosed ones. Otherwise the parser can handle the candidate directly. If later lines contain no possible heading, it returns immediately. If another candidate remains, scanning resumes at the newline after the first.

The searches and scan take linear time overall. Pages with many link fragments or fences may pay for both the initial searches and a full scan. A simple title followed by ordinary prose is the most useful case to measure.
