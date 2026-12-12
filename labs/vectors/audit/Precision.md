# Numerical guarantees for dense search

For finite **stored binary32** coordinates, the returned IDs are the first
`min(k,n)` rows in decreasing mathematical dot or cosine order, breaking
exact ties by increasing input index. Either zero norm gives cosine zero.
This statement assumes successful allocation, stable inputs during each
call, `1 ≤ d ≤ 2³²−1`, `0 ≤ n ≤ 2³²−1` and integer `k ≥ 0`. It concerns the
values after conversion. The native implementation assumes 64-bit indexing,
IEEE binary32 and binary64, preserved subnormals, nearest-even arithmetic
including square root, and the indicated evaluation order. A fused
multiply-add can replace a product and addition. The checks in `vl_ready`
are sanity checks on that environment.

## Exact comparison

Each coordinate equals a signed integer times `2^-149`. For exponent field
`e` and fraction field `f`, the magnitude integer is `f` for `e=0` and
`(2^23+f)·2^(e−1)` otherwise. It is below `2^277`, so an integer dot
or squared norm has magnitude below `2^586`.

In [exact.h](../exact.h), let `B=2^30`. The product of the significands
has at most 48 bits. A shift of at most 506 places it in at most three
digits starting at index at most 16. The low mask needs only the low 30
bits of the unsigned shift. The upper digits come from the original
product. A signed bin has magnitude at most `d(B−1)`. By induction the
incoming carry has magnitude at most `d`, since taking the floor of
`x/B` for `|x|≤dB` preserves this bound. Thus `|x|<2^62` and subtracting
the low digit also fits signed 64 bits. The 20 digits hold the integer
modulo `2^600`. The last carry is zero or −1 and complement plus one
recovers a negative magnitude. Long multiplication steps are bounded by
`(B−1)²+2(B−1)=B²−1`. The 40- and 60-digit outputs hold the full products.

For equal nonzero dot signs, let `Dᵢ` be the integer dot and `Rᵢ` the
integer row squared norm. Compare `D₁²R₂` with `D₂²R₁` for cosine, reversing
the result for negative signs. This is equivalent to ordering the strictly
increasing transform `c·|c|` of cosine after cancelling the common query
norm. Zero and opposite signs are handled first. Python uses the same
integer dots and exact rational keys `Dᵢ·|Dᵢ|/Rᵢ`, with zero for a zero row.

## Certified comparisons

Write `u=2^-53`, `v=2^-24`, `L=(d+32)u < 4.78·10^-7`. For a path of
`m` rounding operations of unit roundoff `w`, put
`γ(m,w)=mw/(1−mw)`. Expanding each rounded operation with a factor
`1+δ`, `|δ|≤w`, perturbs each summand by at most this relative amount
since `(1+w)^m ≤ 1/(1−mw)` and `(1−w)^m ≥ 1−mw`. Absolute dot error is
therefore at most `γ` times the sum of absolute products, bounded by
`QX=‖q‖·‖x‖` by Cauchy–Schwarz.

* Binary32 inputs multiply exactly in binary64. All sums have at most `d+4` rounds per
  term including any lane reduction. Their nonzero values are multiples
  of `2^-298`, with magnitudes below `2^289`. Here `γ(d+4,u)<1.001L`.
  A computed norm has relative error below `2L` by taking the square root
  and rounding once. A rounded product of two norms has error below `5L`.
  Zeros are exact.
* The binary32 pass requires `d≤4096` and every nonzero magnitude in
  `[2^-40,2^40)` for both rows and queries. Products and partial sums
  remain multiples of `2^-126` with magnitudes below `2^93`. The
  [row and panel reductions](../panels.h) have at most `d+5` rounds per
  term, allowing a rounded product and four extra reductions.

The [kernel](../kernel.c) uses tolerances `T₆₄=128(d+8)u` and
`T₃₂=2(d+8)v`. Both are below `0.0005` on their respective domains.
Write `T` for the active tolerance and `A=QX` for dot, `A=1` for cosine
with nonzero norms. For a zero norm both scores and radii are exactly
zero. Otherwise the computed score differs from truth by less than
`0.55TA`. Indeed the dot coefficient is at most `g=γ(d+4,u)` or
`g=γ(d+5,v)<0.501T₃₂`. For cosine the absolute error is at most
`(g+5L+u(1+g))/(1−5L)` by the norm product bound and one division.
Substitution gives the claimed slack in both cases. Even a nonzero
binary64 cosine from cancellation exceeds `2^-590` in magnitude.

Each stored radius lies between `0.99TA` and `1.01TA` using that entry's
own tolerance. A rounded score difference strictly greater than the
rounded sum of radii implies a strict real gap by monotonicity of rounding.
The reverse comparison is symmetric. This works even for mixed precisions.
On overlap the kernel replaces any binary32 estimates with binary64
scores and radii, retaining the same row IDs, and repeats the test.
Caching these refinements preserves the mathematical order. Remaining
overlaps use exact comparison, except two zero radii imply an exact zero tie.

## Guarded block pruning

Let `p` be the pivot, `P=‖p‖`, and `z(x)=x/‖x‖` with `z(0)=0`.
Let `R` and `S` be the maximum distances to the pivot in raw and
`z` coordinates. Cauchy–Schwarz bounds every block score by the exact
pivot score plus `QR` for dot, or plus `S` for cosine.

In [bounds.h](../bounds.h), a norm of rounded differences still has
relative error below `2L` against those differences, using `γ(d+1,u)`
for the squares and sum. One raw subtraction per coordinate thus gives
`|R̂−R|≤4LR`. Reciprocal and coordinate multiplication perturb a normalized
vector by at most `4L` in Euclidean norm, since the original norm has
relative error below `2L`. Subtracting two such vectors gives error below
`10L` including rounding. The norm adds at most `2L(2+10L)<5L`. Hence
`|Ŝ−S|≤15L` after taking maxima. These operations have adequate exponent
range. A nonzero norm lies between `2^-149` and `2^145`, so reciprocal
products are integer multiples of `2^-347`. Even the
square of that step is normal in binary64.

The pivot pass uses its initial tolerance `T`. Its margin
`M=1024L+2T` is exactly representable. With computed pivot
score `ŝ`, the cosine upper bound `fl(ŝ+Ŝ+M)` loses at most `8u` from
the two additions. This is covered along with `0.55T+15L` by `M`.
For dots the evaluated expression is

```text
ŝ + Q̂ · (R̂ + M · (R̂ + P̂)).
```

Expanding with at most six rounding factors per term gives a lower bound
on that expression, with `s` the exact pivot dot,

```text
s − (0.55T + L)QP + (1−7L)QR + 0.99M Q(R+P) ≥ s + QR.
```

Indeed `γ(6,u)<L/4`, the norm factors lose at most `2L` each, and
the raw radius loses at most `4L`. The signed pivot term incurs at most
`LQP` extra arithmetic error. The rounded heap-root score minus radius
is also a valid lower bound on its true score, since subtraction costs
at most `2uA` against slack of `0.44TA` with the root's current tolerance.
Pruning requires a full heap and a **strict** upper-to-lower gap, so no
boundary tie is discarded.

## Packed-panel screen

For a full heap write `H` for the rounded lower bound at its root.
Use `T` of the panel's dot pass and `A=QX`. Let `D̂` be a computed dot
and `D` the true dot. The kernel's `viable()` screen skips a full panel
only if **all eight** lanes pass the corresponding strict test.

* For dot, require `fl(D̂ + 2T Q̂ X̂) < H`. The computed left side is
  at least `D + (1.98−0.55)TA − 2uA ≥ D` by the norm and dot bounds,
  including the final addition, fused or separate. At zero scale it equals
  zero exactly.
* For cosine, require `D̂ < fl((H−2T) Q̂ X̂)`. Zero scale makes this
  `0 < 0`, which fails. Otherwise `|H|<1.001` by the score and radius
  bounds, including any cached refinement. Dividing the right side
  mathematically by `A` gives `H−2T` within `7L` in absolute error
  from the two norm estimates and at most three binary64 operations.
  Thus `D/A < H−1.45T+7L < H` because `T≥34L`.

## Selection

The pivot ordering only swaps two block visits. Blocks align with the
eight-row panels, whose padded lanes are excluded. The heap keeps the
worst retained row at its root, replacing it only with a better row under
the exact order including ID. Thus every processed prefix retains its
best `min(k, rows seen)` rows. Extracting worst first into reverse output
positions gives the stated order. A zero query selects the first IDs.

## Displayed values

For integer magnitude `J`, `display_value` retains its leading 53 bits
or all bits if shorter. It increments exactly when the first discarded
bit is one and either a lower bit is set or the retained integer is odd.
This is nearest-even rounding, including any carry into `2^53`. Applying
the sign and scaling by `2^(discarded count − 298)` is exact in the
binary64 normal range. Python's nearest-even integer conversion and
`ldexp` give the same dot display.

Cosine uses the rounded dot, square roots of rounded squared norms, a
rounded product and division, then clipping to `[−1,1]`. Python cancels
the common power-of-two scaling. Each displayed norm has relative error
below `2u`, giving less than `10u` relative error for nonzero cosine.
Zero is exact. Clipping cannot increase the error. Correct rounding is
guaranteed for the dot display only. Equal displays may mask different
exact scores and never determine the ID order.
