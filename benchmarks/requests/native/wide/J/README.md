# Asset build plan

A catalogue editor tracks 1,024 artworks across four export lanes for
thumbnails, banners, detail views and print. An export prefers an alternate when
approved and available. Otherwise it uses the original. Banners can share a photo.
Each lane has eight recipes and a common rendering tool.

`cases(seed)["asset-build-plan"]` supplies 14,372 editable slots, 15,392
questions and 128 frames. The editor opens a grid, changes artwork, inspects
details and revisits earlier cards. A late job can return a receipt for
outdated artwork. Recipe changes and tool upgrades affect cards off screen.

## Exact receipts

Variant `v = 1024 * lane + asset` chooses profile `p = 8 * lane + style`.
The input blocks in order hold 2,048 file revisions, then one alternate index,
style and saved receipt per variant in three separate blocks, then 32 recipe
revisions and four tool revisions. Alternate indices run from 0 to 1,023 and
address the second half of the files. Styles run from 0 to 7. Only file
revisions, alternate indices, saved receipts and recipe revisions allow `None`.
A missing recipe suspends that profile.

Question blocks give file stamps, profile stamps, selected files, required
receipts, build flags and package masks. Each receipt packs the following
unsigned fields from least to most significant.

| File ID | File revision | Profile ID | Recipe revision | Tool revision |
| --- | --- | --- | --- | --- |
| 11 bits | 20 bits | 5 bits | 12 bits | 10 bits |

These widths are input limits. Each ID and revision pair must identify
immutable content. The resulting 58-bit receipt is exact, with zero valid.
A missing source or suspended profile blocks the export (`None`). Otherwise
its flag is 0 for an exact saved match and 1 for a rebuild. A package returns
`None` if any export is blocked, else one rebuild bit per lane.

## Direct planner

`special(initial, count, compute)` scans the library once and builds flat
tables specific to this layout. Its `apply(edits, requests)` method updates
those tables even for empty requests, then returns answers in request order.

The planner tracks a set of users for each alternate, even while unavailable.
Editing an original invalidates its four variants. Editing an alternate
invalidates its users. Retargeting a variant updates membership and invalidates
that variant. A completed job can flip a cached package bit directly because a
receipt alone cannot change availability. A single recipe edit clears required
receipts and flags for its entire lane plus all package masks. This trades some
extra work on later requests for simple slice updates.

Run `python3 -B -bb check.py` with Python 3.10 or later. It checks each frame
against fresh recursive evaluation, independently decodes required receipts,
reverses request and edit order and checks all 256 transitions between
unblocked masks. Both seeds reach every input and question in 17,960
requests each. Distinct question visits summed over frames are 46,897 for
seed 1 and 46,965 for seed 2. Maximum call depth is five. These are synthetic
coverage counts.
