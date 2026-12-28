# Export type styles as CSS custom property names

A design editor groups text styles by font family, face, font size and line
height. An exporter needs a consistent token name for each style referenced
by the selected layers. For example, the label
`Tile Mono/Semi Bold Italic/16.5px/22px` becomes
`--type-tile-mono_semi-bold-italic_16p5px_22px`.

The editor uses printable ASCII labels. Slashes separate the four fields,
spaces separate words, and the only decimal point appears in a half pixel
size. Lowercase letters, underscores between fields, hyphens between words
and a letter p at the decimal point give a CSS identifier that needs no
escaping. The prefix places the token in the type namespace. Arbitrary
freeform labels could contain conflicting punctuation or require different
case handling.

## First batch

The simple conversion lowercases one label, replaces its three kinds of
punctuation and adds the prefix. The batch implementation can perform all
the substitutions with a single character translation table built during
the call. It joins labels with a newline and the next token's prefix.
The translation leaves that separator unchanged, and no input can contain
a newline. Splitting restores the original boundaries. Only the first name
still needs its prefix.

Up to eight labels go straight through the simple conversion. For larger
requests a dictionary counts distinct labels in first appearance order.
If a single style covers every layer, the exporter computes its name once.
If at most half the labels are distinct, it converts the distinct labels
and looks up each original position, including duplicates. Otherwise it
processes the whole sequence to avoid the lookup pass. These cutoffs are
heuristics. No table or dictionary survives the call.

The dictionary scan costs work even for all distinct labels. Joining,
translating and splitting also require temporary buffers proportional to
the selected text. Small selections can favor the direct conversion, and
moderate repetition can leave useful sharing unexploited.

## Input coverage

Each 16-bit code selects one of eight families, eight weights, two slants,
64 half pixel sizes and eight line height increments. Each combination
has a distinct spelling. An odd stride modulo 65536 traverses every code
once before repeating. The seed chooses the start and stride. The checks
cover both full sets of 8192 labels, smaller batches, manually spelled
examples, permutations, repeated labels and mixed selections.
