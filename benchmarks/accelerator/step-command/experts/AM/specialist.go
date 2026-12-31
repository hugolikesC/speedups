// Package expert advances the three-stroke grain and premix line.
package expert

import "math/big"

// The generated base, count and batch are nonnegative. Check headroom
// before multiplying, since a long run can exceed a signed 64-bit total.
func packedGrams(dst *big.Int, base, count, batch int64) *big.Int {
	const maxSigned int64 = 1<<63 - 1
	if batch == 0 || count <= (maxSigned-base)/batch {
		return dst.SetInt64(base + count*batch)
	}
	var factor, amount big.Int
	dst.Mul(factor.SetInt64(count), amount.SetInt64(batch))
	return dst.Add(dst, factor.SetInt64(base))
}

// Advance assumes the fixed six fields and three gate strokes of this line.
func Advance(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	grain, pan, mix := state[0], state[1], state[2]
	cup, common, packed := state[3], state[4], state[5]
	a, b, c := schedule[0], schedule[1], schedule[2]
	cycles, tail := ticks/3, ticks%3
	var count, batch int64
	if cycles > 0 {
		ga, gb, gc := a[0][6], b[0][6], c[0][6]
		pa, hopper := a[2][6], b[2][6]+c[2][6]

		// Only the original premix hopper misses the first discharge.
		packed += grain + pan + cup + common
		if cycles == 1 {
			cup = mix + pa
		} else {
			// The second discharge replaces the steady hopper contribution
			// with the opening one. All later discharges are identical.
			packed += mix - hopper
			cup = pa + hopper
			count, batch = cycles-1, ga+gb+gc+cup
		}
		grain, pan, mix, common = gc, gb, hopper, ga
	}

	// Neither remaining stroke can discharge the common bin.
	if tail != 0 {
		grain, pan, mix, common = a[0][6], grain, mix+a[2][6], common+pan
	}
	if tail == 2 {
		grain, pan, mix, cup, common = b[0][6], grain, b[2][6], mix, common+pan+cup
	}

	var fields [6]big.Int
	return []*big.Int{
		fields[0].SetInt64(grain),
		fields[1].SetInt64(pan),
		fields[2].SetInt64(mix),
		fields[3].SetInt64(cup),
		fields[4].SetInt64(common),
		packedGrams(&fields[5], packed, count, batch),
	}
}
