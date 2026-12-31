package expert

import "math/big"

// Advance applies the eight-leg crane schedule. Positions and suspended
// mass are measured at the start of the next leg.
func Advance(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	var fields [8]int64
	copy(fields[:], state)
	trips, tail := ticks/8, ticks%8
	var carried int64
	if trips != 0 {
		frame := schedule[3][3][8]
		loaded := schedule[7][3][8]
		// A full trip restores position. Only its first occurrence
		// differs from the plan, by the initial mass discrepancy.
		correction := fields[3] - loaded
		carried = trips*(loaded+frame) + correction
		fields[7] += trips*(loaded-frame) + correction
		fields[3] = loaded
	}

	// Charge at departure, then release the pallet after lowering it.
	// The eighth leg is never part of an incomplete trip.
	axes := [...]int{2, 0, 1, 2, 2, 0, 1}
	for leg, axis := range axes[:tail] {
		step := schedule[leg]
		fields[axis] += step[axis][8]
		fields[axis+4] += fields[3] * step[axis+4][3]
		if leg == 3 {
			fields[7] += fields[3] - step[3][8]
			fields[3] = step[3][8]
		}
	}

	// Each complete crossing has the same three positive absolute spans.
	spans := [...]int64{schedule[1][4][3], schedule[2][5][3], schedule[0][6][3] + schedule[3][6][3]}
	const maxSigned int64 = 1<<63 - 1
	var numbers [8]big.Int
	var weight, factor big.Int
	result := make([]*big.Int, len(fields))
	for i, value := range fields {
		z := &numbers[i]
		result[i] = z
		if i >= 4 && i <= 6 && carried != 0 {
			span := spans[i-4]
			if carried > (maxSigned-value)/span {
				weight.SetInt64(carried)
				factor.SetInt64(span)
				z.Mul(&weight, &factor)
				factor.SetInt64(value)
				z.Add(z, &factor)
				continue
			}
			value += carried * span
		}
		z.SetInt64(value)
	}
	return result
}
