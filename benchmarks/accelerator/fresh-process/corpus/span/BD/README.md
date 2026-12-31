# Reading windows in frequently linked documentation

An editor can compare the shortest paragraph, longest paragraph and total word count for each page or section. Pages linked from more files come first, with relative paths breaking ties. Repeated links and self-links add no votes.

A paragraph runs until a blank line, a hash heading or a code fence. Words are whitespace-separated tokens. Headings and fenced code are excluded. Inline markup and list markers can count as words. This approximation misses some Markdown syntax.

Each page precedes its nonempty sections in reading order. Sections include nested topics. Identical spans appear once. A page without prose gives an empty window with no extrema and zero words.

Processing stops at 1,024 windows or 65,535 paragraphs. The paragraph limit can truncate the last page and its open sections. Individual counts are capped at 2,147,483,647 words.
