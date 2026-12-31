# Reviewing Markdown file sizes and outgoing links

Each row records the UTF-8 byte length of a document and the number of supplied outgoing Markdown links, including repeats. Each answer gives a file count and a link total. Reviewers can compare navigation density among similarly sized documents.

Reports cover the entire corpus, then consecutive pages of 50 files in relative path order. Remaining slots go to directory subtrees with at least two files, largest first and earlier paths first on ties. Identical spans appear once. Reports can overlap. No documents are dropped.

Each span gets eight disjoint size bands, starting at 0, 1, 512, 1024, 2048, 4096, 8192 and 16384 bytes. The 1024-request limit permits 128 spans. Byte lengths saturate at 2147483646 to preserve an exclusive upper bound. Link counts saturate at 2147483647.
