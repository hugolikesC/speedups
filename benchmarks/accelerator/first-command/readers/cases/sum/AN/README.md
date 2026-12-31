# Empty inventory updates still need both tables

Two warehouse teams send four signed stock adjustments per row. An empty
array means the team reported no changes. A missing table leaves the
report incomplete.

The empty case supplies both arrays. Spaced puts an empty blue table
first, escapes letters in both names and uses negative zero alongside
both integer limits. Mixed gives both teams work. Capacity puts 16,384
rows in blue before an empty red table.

Missing omits blue. Unfinished leaves its empty array unclosed. Padded
changes negative zero to the illegal spelling `-00`. Overflow replaces the
last blue value with a 129-digit integer.

The checker decodes JSON independently, checks exact types and bounds,
and verifies that repairing each rejected document restores its valid
counterpart byte for byte.
