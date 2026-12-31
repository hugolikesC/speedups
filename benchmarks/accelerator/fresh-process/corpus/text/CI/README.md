# Finding recurring commands in documentation examples

An editor updating a command can check where its name recurs. Each page supplies the first command-like ASCII token in its retained examples. Searches cover that page, its first retained outgoing neighbor, the directory subtree and the complete sample. Identical requests appear once.

Keep up to 512 bytes of complete lines from closed backtick or tilde fences per page. Skip pages without a suitable token. Above 256 eligible pages, select 128 evenly across sorted paths, add linked neighbors and fill remaining places from the other pages in path order at even intervals.

Counts include overlapping, case-sensitive byte matches inside longer names, comments and output. Line breaks prevent matches across excerpts. Prompt recognition is approximate. Truncation and sampling can omit relevant examples.
