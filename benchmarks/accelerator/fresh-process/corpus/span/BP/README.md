# Reviewing code examples across a manual

Editors can compare the smallest and largest example workloads per file and the total lines to review in each group. Each file contributes its number of lines inside backtick or tilde fences, including blank lines and excluding delimiters. Files without examples contribute zero.

Requests cover the full manual and consecutive packets of ten files in path order, including any shorter final packet. Additional groups cover directory subtrees and consecutive runs of pages linked from one document. Only groups of at least two files qualify as extras. Duplicate ranges merge. The longest extras fit first under the 1,024 request limit, breaking ties by starting position.

The scanner allows up to three leading spaces and counts unclosed blocks through the end. It ignores Markdown container structure. Counts saturate at 2,147,483,647 per file.
