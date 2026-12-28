# Exporting typography styles to CSS

A design tool stores text styles in a slash-separated hierarchy. Its
stylesheet uses lowercase custom property names with hyphens in place of
slashes and spaces. The export supplies a CSS reference for each selected
style, including repeated selections.

For example, `Serif/Card Heading/Bold Italic/18px` becomes
`var(--serif-card-heading-bold-italic-18px)`. The property definitions
belong to the stylesheet. This operation only creates references.

## Inputs

The catalogue combines eight type families, eight roles, eight weights,
two slants and 64 sizes from 8 through 71 pixels. These give 65,536
distinct printable ASCII labels. The seed sets a starting point and an
odd stride. Since the catalogue size is a power of two, an odd stride
visits every combination before repeating. Any requested prefix through
8,192 labels is therefore distinct. Labels use only letters, digits,
spaces and slashes. Other punctuation may require CSS escaping.

## One translation per batch

`convert` lowercases a label, replaces both separators and adds the CSS
wrapper. For a larger batch, `fast` joins the labels with a closing
parenthesis, a NUL character and the opening text `var(--`. Each join
supplies the end of one reference and the beginning of the next.

One translation table built during the call maps ASCII capitals to
lowercase and both separators to hyphens. It leaves the inserted text
unchanged. Splitting at NUL recovers the references because printable
labels cannot contain NUL. Only the first opening and last closing still
need adding. This method assumes printable ASCII throughout.

For more than eight inputs, a sample of at most 128 labels decides
whether to count distinct names. If the count is one, the export repeats
a single reference. If at least half the positions are repeats, the
dictionary supplies names in insertion order. Filling its values in that
order and gathering by the original labels restores every position.
Whenever eight or fewer names need conversion, the ordinary function
handles them directly.

Sampling can miss regularly spaced repeats. Counting names may add work
when a few duplicates are concentrated in the sample. Joining and
splitting also need temporary space proportional to the combined text,
which can outweigh the saved calls on short labels. No state survives
the export.

Run `python3 -B -bb check.py` for the worked examples, complete large
catalogue samples, reordered selections and mixed batches.
