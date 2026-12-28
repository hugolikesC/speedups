# Proofing museum display labels

Staff preview the labels on a group of gallery panels and highlight references to other exhibits. Each reply contains one row per requested panel in order, including repeats. A row holds the panel ID, the complete display text and every reference in reading order. Each reference pairs the target code with its half-open character span in that text. Staff can use the span to highlight just the code.

## From assignments to highlights

The input pairs initial field entries with a sequence of frames. Each frame supplies panel IDs and absolute field replacements. All replacements take effect before the preview, even on a frame with no panels. Panel, gallery, exhibit and caption keys are distinct strings. Every selected field must exist.

1. A watched lookup reads the panel's gallery and exhibit code. The gallery selects the studio or family edition. The exhibit code selects a title and the edition plus code selects a caption. Switching editions changes which future caption edits matter, even if the words happen to be identical.
2. The first transformation collapses whitespace in the title and caption. The second formats a heading such as `EX-0001 · Red Arc` and adds a new line only for a nonempty caption. Several panels can share the same copy.
3. Search runs on these finished strings. It recognizes the case-sensitive words `See` or `See also` followed by a space and `EX-` with four ASCII digits. Word boundaries apply before `See` and after the code. A line break between words in a draft can become a space in a label. Searching the draft would give different matches or offsets.

The ordinary Python path updates a dictionary, renders each panel and uses a compiled expression with `finditer`. The integrated path uses `watch`, two `then` stages and one `search` object. It can reuse unaffected panel results, shared intermediate values and exact matches on repeated labels.

## Two preview sessions

Both sessions start from the same synthetic print exhibition. Each requests 48 panels in each of 16 frames. The local session keeps a selection for four frames while staff edit copy and occasionally change assignments or editions. The turnover session previews a new layout on each subsequent frame, replacing panel assignments and revising several captions.

Tracking field reads, storing text, hashing labels and materializing matches all cost work. Short labels are cheap to render and scan directly. Frequent layout changes, small caches and verification can reduce the benefit of reuse.
