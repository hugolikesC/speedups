# Hourly sort keys for a photo catalogue

A contact sheet editor switches between proofs, page layout and finishing. Each workspace keeps its own tag filters and clock settings. The editor needs one key per tile so it can group visible photos by hour while keeping the original tile positions available. A pinned reference can occur again in the grid. The output preserves both positions.

## Inputs and result

Each nonnegative photo descriptor packs metadata for a single project week. Bit numbers start at zero.

| Bits | Meaning |
| --- | --- |
| 0–7 | Tag byte |
| 8–21 | Capture minute, or zero if unavailable |
| 22–35 | Import minute |
| 36–62 | Catalogue number |

Minutes use codes 1 through 10,080, starting with the first minute of the week. The import stamp is always present. The tag bits in increasing order mean interior, wide, detail, evening, bracketed exposure, rendered copy, selected and rejected. The catalogue number distinguishes photos with identical metadata.

Apply every field replacement before evaluating a frame. The field `view` selects `proof`, `layout` or `finish` using 0, 1 or 2. Each prefix has four settings.

* `_require` and `_hide` are eight-bit masks. A tile must have all required tags and none of the hidden tags.
* `_import` selects import time when set to 1. With 0, use capture time if present and otherwise import time.
* `_oldest` selects oldest first when set to 1 and newest first with 0.

The score is −1 for a filtered photo. For a visible photo with minute code t it is t − 1 for newest first and 10,080 − t for oldest first. The second stage maps −1 to 0 and divides visible scores by 60, rounding down and adding one. The display uses descending keys. For example, minute codes 1 and 60 both get key 1 in newest-first order, and code 61 gets key 2. In oldest-first order their keys are 168, 168 and 167. The answer contains the keys in input order, with no sorting or removal of tiles.

## Workloads

The synthetic project covers six days of architectural photography. Selected shots may have a rendered copy imported the next day. Some copies have lost their capture stamp. Each stream has 36 frames.

The ordinary review cycles among workspaces using the current and preceding day's contact sheets, wrapping around the project. Three pinned photos also remain in each grid. A reviewer returns to an unchanged sheet, adjusts its filter and checks another view. The adverse review scrolls through the project with an independent cursor in each workspace. Adjacent visits can share many photos while the exact ordered lists, filters and clock choices change.

## Specialist and transfer

The specialist reads the active settings once per frame. It indexes each exact ordered sheet by its tuple of descriptors, then retains its tag bytes, requested hour columns and completed results for settings already used. Settings are keyed by value, so restoring a filter can recover its previous answer. Inactive workspace changes cannot affect that answer.

The visible hour for a one-based stamp is its ceiling after division by 60. Reversing direction replaces hour h with 169 − h. Both columns fit in bytes. A separate 256-entry table maps each tag byte to zero or one. Starting with a single allowed entry, each added bit doubles the table. Its lower half lacks the bit and its upper half contains it. A required bit blocks the lower half, an excluded bit blocks the upper half, and an unrestricted bit copies both halves. Conflicting masks block everything. Translating the tags and multiplying these flags by the hour keys produces the complete frame.

A general runtime could cache a batch's immutable projections separately from the calculations that depend on settings. A small finite input domain can support a per-setting lookup table. Reuse requires exact ordered inputs and all relevant field values, including the values that select a branch. The specialist conservatively includes both clock settings even when every tile is hidden.

Setup and storage are local to one call. Tuple lookup can still inspect the entire sheet. Reordering or scrolling can force fresh column construction, and retaining many distinct sheets costs memory proportional to their combined lengths. The byte representation relies on eight tags and at most 168 hour groups.

Run `python3 -B check.py` for direct comparisons on seeds 1 and 2, truncated runs, a hand-calculated strip, all tag bytes, both endpoints of every hour and retained replies.
