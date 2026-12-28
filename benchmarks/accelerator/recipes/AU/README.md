# Printing labels for a public garden

An exhibit coordinator compares possible rails for each set of plant exhibit labels. Each preview asks how long the printed strip will be, how much extension the rail needs and which roll can print the whole job. Alternatives share the same inventory. Previewing a placement reserves no space and consumes no tape.

## Measuring a sheet

Each line of the exhibit's print file holds one caption. The file accepts printable ASCII, tabs and line feeds. Ignore blank lines. Trim spaces and tabs at both ends of a caption and collapse each interior run to one space. Each printed character occupies 6 mm. A label also needs a 6 mm margin on each end. The cut labels sit edge to edge.

For example, the two lines `A B` and `C` require 30 mm and 18 mm. Replacing the line feed with a space gives one 42 mm label. The middle gap occupies one cell and the two inner margins disappear.

The direct version splits and rejoins words on each edited sheet. The integrated version builds one weighted scanner per exhibit. Its three states distinguish a fresh line, printed text and a pending space. A following glyph consumes that space. A line feed discards it and adds the margins for a nonempty line. The terminal state accounts for a last caption with no line feed. A splice can change how an untouched suffix is interpreted. The scanner can reuse a region when it knows the result for the incoming state.

## Checking a placement

The measured millimetres become watched fields alongside rail lengths, extension limits and the two remaining roll lengths. Each alternative returns `(length, extension_needed, status)`. An empty sheet returns two zeros and `empty`. The extension limit matters only when the base rail is too short. If the required extension exceeds the limit, the result is `rail short` and no roll is consulted. Otherwise choose `loaded` if possible, then `spare`, then `roll short`. Exact fits qualify. Editing a caption without changing the printed length leaves the planning field unchanged.

## Inputs and tradeoffs

Setup contains named sheets and nonnegative resource lengths in millimetres. Exhibit names, rail names, their `_extra` fields and the two roll names must be distinct. Each frame supplies ordered edits, absolute resource replacements and exhibit and rail pairs. Each edit names a sheet, a half-open byte range in its latest version and replacement bytes. All updates precede the previews. Replies preserve request order and duplicates.

The local stream keeps the placement board open during small copy edits and occasional inventory changes. Turnover replaces three whole sheets per update, refreshes inventory and changes the rail shortlist. Replacing a sheet can leave little scan work to reuse. For short sheets and simple comparisons, building scan tables and tracking reads can cost more than ordinary byte operations and fresh placement checks.
