# How many words fall in long paragraphs?

Editors can compare paragraph counts and total words across four size bands of up to 160, 161–400, 401–800 and over 800 characters. Rows pair Unicode code point counts with whitespace token counts, capped at 2,147,483,646 and 2,147,483,647 respectively. Blank lines and hash headings separate blocks. Trimmed lines join with one space. Headings and fenced code are excluded. Lists and inline markup can skew estimates.

Pages contribute one block per round up to 64,000 rows. Pages with more distinct referring files go first, breaking ties by path. Rows then follow folder, path and source order. Reports cover the retained corpus, then each priority page’s immediate folder, page and largest section by block count. Preambles qualify and the earliest tied section wins. Reporting stops at 256 distinct spans.
