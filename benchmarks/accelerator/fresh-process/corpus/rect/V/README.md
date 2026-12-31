# Reviewing opening headings

Editors can count files in eight heading length bands and sum the words in those files to estimate review scope. Each file contributes one row. The key counts Unicode code points in the first ATX heading after removing its delimiters. Missing headings use −1 and blank headings use zero. Words are Unicode alphanumeric runs, including headings. Both measures exclude fenced code. Inline markup remains and the scanner misses underlined headings.

Requests cover the corpus, batches of 50 files in path order and directory subtrees containing at least two files. Incoming link counts prioritize each list. Duplicate spans collapse and only the first 128 distinct spans remain. All files remain represented. Heading lengths and word counts saturate at 2,147,483,646 and 2,147,483,647 respectively.
