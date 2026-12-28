# Cutting diffusion panels for studio lights

A workshop quotes how many identical panels it can cut from a remnant of
non-directional diffusion film. Each quote describes an independent roll.
The cutter slices full-width bands, then cuts each band into panels in one
orientation. It may rotate the panel template by a quarter turn between
bands. Adjacent panels in a band need a gap, as do adjacent bands. No gap
is charged at the outside edges. The answer is the maximum panel count under
these cutting rules. Arbitrary two-dimensional layouts are outside the model.

A ticket contains five ASCII decimal integers separated by single spaces,
in millimetres. They give roll width, two panel dimensions, gap and roll
length in that order. Dimensions are positive and the gap may be zero.
For `1002 600 400 2 1002`, a 600 mm band holds two panels and a 400 mm band
holds one. With their 2 mm gap they fill the roll length exactly. Neither
orientation alone yields more than two. Shorten the roll by 1 mm and the
answer drops from three to two.

The generator quotes each template across eight stock widths. The same
setups recur with different remnant lengths. An odd step of 1877 modulo
16384 visits every length offset before repeating, so the first 8192
tickets all have distinct lengths for each seed.

## Computing one quote

Adding the gap to each panel dimension and both roll dimensions accounts
for internal spacing. For example, three panels of width 400 with a gap
of 2 need 1204 mm, equivalent to testing 3 times 402 against the roll
width plus 2. With these adjusted dimensions, integer division gives the
number of panels across each band. The direct method tries each feasible
number of taller bands. For each choice it fills the remainder with shorter
bands. This covers an optimum since a further band never decreases yield.

## Reusing a cutting plan

The batch method computes each distinct ticket once. It also shares a plan
across tickets with the same first four fields. Both dictionaries start
empty and are discarded on return. Looking up answers in original order
preserves duplicates.

Let a band of adjusted height `a` yield `p` panels and one of height `b`
yield `q`. Choose the order so `p * b >= q * a`. Start with as many bands
of height `a` as fit. When `q` is zero this already gives the optimum.
Otherwise two exchanges bound the number of alternate bands worth trying.

* With `d = gcd(p, q)`, replace `p // d` alternate bands by `q // d`
  preferred bands for the same yield in at most the same length.
* With `e = gcd(a, b)`, replace `a // e` alternate bands by `b // e`
  preferred bands for at least the same yield in exactly the same length.

Thus some optimum uses fewer alternate bands than either bound. For a
candidate count `y`, divide its length `y * b` by `a` to get quotient
`t` and remainder `r`. If the roll can hold the alternate bands and its
unused length covers `r`, the gain is `y * q - t * p`. Otherwise the
candidate is impossible or costs one more preferred band. That extra band
rules out improvement since `y * q <= y * b * p / a < (t + 1) * p`.
Store positive gains in descending order and take the first feasible one.

Each plan considers at most 17 alternate counts on generated tickets,
since no band yields more than 18 panels. Plan construction, sorting and
dictionary lookups can cost more than direct enumeration on short rolls
or batches with few repeated setups. Memory grows with the distinct
tickets, stored choices and returned tuple. Much wider stock relative to
panel size could also raise the exchange bound.
