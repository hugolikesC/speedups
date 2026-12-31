// Package expert advances the four-command planar calibration arm.
package expert

import "math/big"

// Keep the six results together. Each integer has its own backing capacity
// for up to 64 bits even on hosts with 32-bit words.
type armAnswer struct {
	fields  [6]big.Int
	storage [6][2]big.Word
	refs    [6]*big.Int
}

func pack(ex, ey, x, y, tx, ty int64) []*big.Int {
	out := new(armAnswer)
	for i, v := range [...]int64{ex, ey, x, y, tx, ty} {
		z := &out.fields[i]
		z.SetBits(out.storage[i][:])
		out.refs[i] = z.SetInt64(v)
	}
	return out.refs[:]
}

// Advance returns the elbow, tip and sums of the new tip coordinates.
// The generated shoulder is within 809 mm of zero on either axis and
// reach is at most 554 mm. Even 10^15 samples fit in signed 64 bits.
func Advance(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	ex, ey := state[0], state[1]
	x, y := state[2], state[3]
	tx, ty := state[4], state[5]
	if ticks == 0 {
		return pack(ex, ey, x, y, tx, ty)
	}

	swing := schedule[0]
	s, d := swing[0][6], swing[1][6]
	groups := ticks / 4
	if groups != 0 {
		// The shoulder is half of (cx, cy). Every complete group adds
		// four shoulder positions and alternates the sign of its offsets.
		cx, cy := s-d, s+d
		tx += 2 * groups * cx
		ty += 2 * groups * cy
		if groups&1 == 1 {
			// The four offsets sum to twice the displacement from
			// the original elbow to the first sampled tip.
			tx += 2 * (s - y - ex)
			ty += 2 * (d + x - ey)
			ex, ey, x, y = cx-ex, cy-ey, cx-x, cy-y
		}
	}

	// The remaining commands can only be swing, bend and swing.
	tail := ticks % 4
	if tail >= 1 {
		ex, ey, x, y = s-ey, d+ex, s-y, d+x
		tx += x
		ty += y
	}
	if tail >= 2 {
		x, y = ex+y-ey, ey+ex-x
		tx += x
		ty += y
	}
	if tail == 3 {
		ex, ey, x, y = s-ey, d+ex, s-y, d+x
		tx += x
		ty += y
	}
	return pack(ex, ey, x, y, tx, ty)
}
