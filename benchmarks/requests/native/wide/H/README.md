# Source review pane

This workload asks where to draw code and inline warnings as a reviewer moves between files. It uses 3,184 real lines from 15 Python files in the public `labs/streaming` directory. The navigation, window widths, warning policies and dismissals are simulated. The workload makes no claim about past review sessions.

Run `python3 -B -bb -W error check.py` from this directory in the full repository. The code uses Python 3.10+ and the standard library. The file manifest in `project.py` pins the names, line counts and raw SHA-256 digests for the source snapshot designated `8bb179f`. Keep the original LF endings. A changed digest stops generation.

## Measurements and requests

`cases(1)` returns a single case named `source-review-pane`. Generation reads the pinned files as UTF-8 without importing them. Tabs advance to eight-column stops. Each other code point within a line counts as one column regardless of its rendered width. Each line contributes its width, leading indentation and a flag permitting warnings. Blank lines and lines starting with `#` after indentation start exempt. This is a textual rule, so a line inside a multiline string may also match.

The reviewer opens each file, dismisses a warning and changes the layout. On a second pass the warning limit changes while annotations are hidden. Restoring annotations makes those edits visible. Each drawn page asks for the scroll extent, a 24-line window and the active selection.

For seed 1 there are **9,597 inputs, 12,736 questions and 90 frames**, including five edits-only frames. The 5,775 requests reach 51,417 distinct question and frame pairs. The deepest path has nine calls. The replay edits 94 distinct input positions while keeping the measured line widths and indentation fixed.

## Schema and direct alternative

With `N = 3184`, inputs start with three consecutive arrays of length `N` for width, indentation and eligibility. Each file then has three controls in manifest order. They are a positive wrap width or `None` for no wrapping, a nonnegative warning limit and an inline display switch. Lengths are nonnegative integers and flags are integer zero or one.

Question `k*N + i` concerns global line `i` in file order, starting from zero.

| k | Result |
|---|---|
| 0 | Text rows with continuation indentation capped at half the wrap width |
| 1 | Excess columns above the limit, or zero for an exempt line |
| 2 | Text rows plus one row for an active inline warning |
| 3 | Cumulative height through this line within its file |

The graph reuses an earlier bottom edge by clearing the lowest set bit of the file-local prefix length. It adds heights for the remaining lines. The longest file has 529 lines, so this takes at most nine prefix calls plus two nested calls.

`special` maintains separate text prefix sums and warning bitsets. Earlier lines occupy higher bits. A right shift and population count give the warning rows through the requested line. Toggling eligibility on an over-limit line flips one bit in a live mask. Changing the warning limit invalidates that mask. Rewrapping can require a scan of the affected file. These choices exploit the fixed file boundaries and one-row warnings.

`check.py` compares ordinary and split pages with a fresh recursive memo per frame. Extra checks cover every question, changes to line geometry, retained replies and all 24 orders of a simultaneous four-field edit.
