# Checking benchmark instructions before a rename

A maintainer changing a command flag or dataset name can check where it recurs. The builder selects command lines when the path, current heading or command suggests benchmarking. It includes backslash continuations and joins whole lines with line feeds. In path order it keeps up to 2,048 bytes per page and 131,071 bytes overall.

Search terms include flags, common data filenames and values of selected input options. Directory prefixes are removed. Each term of 1 to 64 bytes gets searches across all retained text, its own page and the first other retained page it links to. The first 1,024 distinct requests survive.

Counts include overlapping literal matches, even inside longer names. The parser can miss unfamiliar shells or mistake output filenames for inputs. Later pages may be omitted.
