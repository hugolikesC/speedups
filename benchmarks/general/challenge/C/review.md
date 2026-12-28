# Building balanced outputs from two words

Run `python3 -B check.py path/to/trial.py` with the trusted reference file. The competitor itself is standalone. The checks compared complete values and exact types for 8,542 payloads, including all four jobs at seeds 1 and 2, plus 5,850 rotations and 78,538 finite windows. No mismatch was found.

## Full schedules

Let `z = base - rate` and `o = rate`. At phase below `z`, emit word L and add `o`. Otherwise emit H and subtract `z`. If `z = q*o + r`, start in the smaller interval from zero through `o+r-1`. Below `r` the next action is L. At or above `r`, exactly `q` copies of L precede H. Replace H by that concatenation and reduce `z` to `r`. The other direction appends copies of H to L. Starting at zero, Euclidean division leaves a primitive word repeated `g = gcd(base, rate)` times.

For one-byte directions, the determinant of the two words' lengths and high counts stays one. Thus the signed length of the adjacent word is an inverse of the primitive high count modulo the primitive length `p`. Rotating by this inverse times the reduced phase gives the desired schedule.

Two closed forms remove position tracking entirely.

* On a centered edge, opposite rounded minor coordinates add to the minor distance, plus one at a half tie. The area correction before orientation is minus the tie count, equal to `-g` for even `p` and zero otherwise.
* For `R` rows and `G` groups, the remainders of successive endpoints average `(G-gcd(R,G))/2`. The endpoint sum is `(R*(G+1)-G+gcd(R,G))//2`. Substituting the actual variable-width encodings preserves their order.

## Partial schedules

For camera frames a starting phase outside the smaller interval lies inside a replacement word. Move back by `(phase-r)//o` low tokens and skip those leading bytes when emitting the window. Swapping the words and complementing the phase lets one rule handle both directions. Stop before constructing a token as long as the request. At that point two high starts are at least that far apart, so only a few runs are needed. A finished primitive repeats directly. A mask of zero and all-one bytes selects rotating channel IDs with integer AND.

The position sum shares these divisions. With token lengths L and H, the remaining `k` positions have the form

```
H*j + L*((z*j+b)//o),  0 <= j < k
```

up to translation and reflection. Initially both lengths are one and `b = base-1-phase`. Remove integer quotients by writing `z = q*o+r`, `b = c*o+s`. The spacing is at least `D = H+q*L`, so at most one term remains if D reaches the window length.

Otherwise set `k2,t = divmod(k*r+s,o)`. Summing the residual quotients by levels gives the new sum of `(o*i+t)//r` over `0 <= i < k2`. To see that the positions still fit, take the indices where `(r*j+s)//o` increases at the next step. In reverse order these are `j = k-1-(o*i+t)//r`, with current quotient `k2-1-i`. Substituting gives a constant minus `L*i + D*((o*i+t)//r)`. The next list is therefore a reflected subset of the old one. A zero remainder gives an empty list.

## Limits

On the two short-stroke jobs, 251 of 366 nonempty edges shorter than 12 used direct formulas. The reference visits 1,886 individual ticks on those 366 edges. These counts do not establish a speed ranking. The strongest objection is output cost. Rotations copy bytes, and channel selection builds full-width integers. A short repeating period or sparse carries can favor the reference controls. This transfers to constant-rate integer schedules with fixed output tokens. Changing the rate at each tick removes the shared structure.
