# Three stops for a museum printmaking trail

A museum editor wants three labels that explain how prints are made. Each revision supplies complete gallery sheets in walking order. A sheet can include a heading, objects on reserve and entries like this one.

```text
DISPLAY EA-1048 | Amber arches | A carved block transfers ink to paper in this woodcut.
```

An eligible line starts with `DISPLAY` and a space, then a code of two uppercase ASCII letters, a hyphen and four digits. The fields use a space on each side of the vertical bar. Titles and label bodies are nonempty, occupy one line and contain no vertical bar. Sheets use LF line endings. Each revision needs at least three eligible entries across all sheets.

Search captures the code, title and body. Only the body contributes to relevance. The map stage folds case, splits on whitespace and strips periods, commas, exclamation marks, question marks and parentheses from word ends for vocabulary matching. It records three presence flags and the original word count. The next stage awards each criterion once.

| Points | Criterion |
| --- | --- |
| 8 | Names etching, engraving, woodcut, linocut or screenprint |
| 4 | Mentions a block, plate, press, roller, screen or stencil |
| 2 | Mentions cloth, ink, paper or silk |
| 1 | Uses at most 20 words |

The three highest scores win. Ties follow sheet order and then text order. Each result gives the zero-based sheet index, start and exclusive end of the label body in characters, exhibit code and title.

## Reusing work across revisions

The direct calculation scans with `finditer` and uses a stable sort. The integrated calculation calls `search.apply` on all sheets, then passes captured bodies in match order to `map(...).then(...).top(3)`. Two exhibits with identical wording remain separate candidates. Winning positions always resolve against the current matches, so an edited heading can shift a target even when every score stays the same.

In the local stream, one gallery changes per revision. Search can reuse entire unchanged sheets. Reordered labels can reuse their text analysis, and different bodies can share a score when their evidence agrees. The turnover stream replaces every gallery collection. New text reduces reuse, and building match records, checking caches and maintaining a ranking can cost more than scanning and sorting short lists directly.

The checks include a Unicode heading that shifts the spans, duplicate wording, a reserve object entering the display and a one-word edit that changes the winner.
