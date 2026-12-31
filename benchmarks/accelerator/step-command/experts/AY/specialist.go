// Package expert advances the eight-frame moth and its two trail sums.
package expert

import "math/big"

// axisAY returns position, velocity and the sum of sampled endpoints.
func axisAY(state []int64, schedule [][][]int64, ticks int64, axis int) (*big.Int, *big.Int, *big.Int) {
	row := axis + 2
	a, b := schedule[0][row][6], schedule[1][row][6]
	c, d := schedule[2][row][6], schedule[3][row][6]

	// Opposite poses have opposite deviations from the cruise velocity.
	// Thus a+b+c+d takes the initial deviation to its negative.
	wave := -(a + b + c + d) / 2
	cruise := state[row] - wave
	// Sum the four relative velocities, 4*wave + 4*a + 3*b + 2*c + d.
	halfShift := 2*a + b - d

	r := ticks % 4
	kicks := [3]int64{a, b, c}
	var displacement, samples int64
	for _, kick := range kicks[:r] {
		wave += kick
		displacement += wave
		samples += displacement
	}
	if ticks%8 >= 4 {
		// Summing the first four relative positions gives
		// 10*initialWave + 10*a + 6*b + 3*c + d.
		firstFour := 5*a + b - 2*c - 4*d
		samples = firstFour + r*halfShift - samples
		displacement = halfShift - displacement
		wave = -wave
	}

	// Each pair of endpoints four frames apart contributes halfShift.
	// Initial position is at most 4592 and the relative displacement
	// never exceeds 4*30 in magnitude. The offset fits even at 10^15.
	distance := ticks * cruise
	position := state[axis] + distance + displacement
	offset := state[axis+4] + ticks*state[axis] + 4*(ticks/8)*halfShift + samples
	var total *big.Int
	switch {
	case cruise == 0:
		total = big.NewInt(offset)
	case ticks <= 1<<29:
		// At speed at most 31 the triangular term stays below 2^62.
		total = big.NewInt(offset + ticks*(ticks+1)/2*cruise)
	default:
		// Divide the even factor before forming the only wide product.
		factor := ticks + 1
		if ticks%2 == 0 {
			distance /= 2
		} else {
			factor /= 2
		}
		total = new(big.Int).Mul(big.NewInt(distance), big.NewInt(factor))
		total.Add(total, big.NewInt(offset))
	}
	return big.NewInt(position), big.NewInt(cruise + wave), total
}

// Advance uses the generated ellipse at any starting phase, in either direction.
func Advance(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	x, vx, sx := axisAY(state, schedule, ticks, 0)
	y, vy, sy := axisAY(state, schedule, ticks, 1)
	return []*big.Int{x, y, vx, vy, sx, sy}
}
