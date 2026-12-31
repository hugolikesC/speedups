// Package engine advances bounded affine schedules with checked int64 arithmetic.
package engine

import "slices"

const (
	ciHigh   int64 = 1<<63 - 1
	ciLow    int64 = -1 << 63
	ciNarrow int64 = 1 << 29
)

// Subtract directly so the minimum integer never needs to be negated.
func ciSubtract(a, b int64) (int64, bool) {
	if b > 0 && a < ciLow+b || b < 0 && a > ciHigh+b {
		return 0, false
	}
	return a - b, true
}

// Add a*b to sum. Division truncates toward zero, giving inclusive bounds
// for each sign. The special cases also exclude ciLow divided by -1.
func ciAccumulate(sum, a, b int64) (int64, bool) {
	if a == 0 || b == 0 {
		return sum, true
	}
	if a == -1 {
		return ciSubtract(sum, b)
	}
	if b == -1 {
		return ciSubtract(sum, a)
	}
	if a != 1 && (a < -1<<31 || a >= 1<<31 || b < -1<<31 || b >= 1<<31) {
		if a > 0 {
			if b > ciHigh/a || b < ciLow/a {
				return 0, false
			}
		} else if b < ciHigh/a || b > ciLow/a {
			return 0, false
		}
	}
	p := a * b
	if p > 0 && sum > ciHigh-p || p < 0 && sum < ciLow-p {
		return 0, false
	}
	return sum + p, true
}

func ciSmall(row []int64) bool {
	for _, v := range row {
		if v < -ciNarrow || v > ciNarrow {
			return false
		}
	}
	return true
}

// For narrow operands, every partial sum has magnitude at most
// 16 * 2^58 + 2^29. Read the complete old state before committing.
func ciApply(x []int64, step [][]int64, narrow bool) bool {
	d := len(x)
	var next [16]int64
	narrow = narrow && ciSmall(x)
	for i, row := range step {
		sum := row[d]
		if narrow {
			for j, a := range row[:d] {
				sum += a * x[j]
			}
		} else {
			for j, a := range row[:d] {
				if a != 0 {
					var ok bool
					sum, ok = ciAccumulate(sum, a, x[j])
					if !ok {
						return false
					}
				}
			}
		}
		next[i] = sum
	}
	copy(x, next[:d])
	return true
}

// Only called on bounded prefixes, individual periods or the remainder.
func ciWalk(x []int64, schedule [][][]int64, count int64) bool {
	i := 0
	for ; count > 0; count-- {
		if !ciApply(x, schedule[i], true) {
			return false
		}
		i++
		if i == len(schedule) {
			i = 0
		}
	}
	return true
}

// For affine F, if two consecutive differences equal v, then its linear
// part fixes v. Every later difference is v, even if other directions grow.
// A failed probe must leave x untouched for the matrix calculation.
func ciOrbit(x []int64, schedule [][][]int64, periods int64) bool {
	var one, two [16]int64
	a, b := one[:len(x)], two[:len(x)]
	p := int64(len(schedule))
	copy(a, x)
	if !ciWalk(a, schedule, p) {
		return false
	}
	if slices.Equal(a, x) {
		return true
	}
	copy(b, a)
	if !ciWalk(b, schedule, p) {
		return false
	}
	if slices.Equal(a, b) {
		copy(x, a)
		return true
	}
	if slices.Equal(b, x) {
		if periods&1 != 0 {
			copy(x, a)
		}
		return true
	}
	for i, v := range x {
		first, ok := ciSubtract(a[i], v)
		if !ok {
			return false
		}
		second, ok := ciSubtract(b[i], a[i])
		if !ok || second != first {
			return false
		}
		b[i], ok = ciAccumulate(v, periods, first)
		if !ok {
			return false
		}
	}
	copy(x, b)
	return true
}

// Compose left after right into distinct storage. The affine offset is
// accumulated in the last column, starting with the offset from left.
func ciCompose(dst, left, right [][]int64, narrow bool) (bool, bool) {
	d := len(left)
	small := true
	for i, row := range left {
		out := dst[i]
		clear(out)
		out[d] = row[d]
		for k, a := range row[:d] {
			if a == 0 {
				continue
			}
			if narrow {
				for j, b := range right[k] {
					out[j] += a * b
				}
			} else {
				for j, b := range right[k] {
					if b != 0 {
						var ok bool
						out[j], ok = ciAccumulate(out[j], a, b)
						if !ok {
							return false, false
						}
					}
				}
			}
		}
		small = small && ciSmall(out)
	}
	return small, true
}

func ciPower(x []int64, schedule [][][]int64, periods int64) bool {
	d := len(x)
	var storage [2][16][17]int64
	var rows [2][16][]int64
	for i := range d {
		rows[0][i] = storage[0][i][:d+1]
		rows[1][i] = storage[1][i][:d+1]
	}
	bank := 0
	power := schedule[0]
	narrow := true
	for _, step := range schedule[1:] {
		dst := rows[bank][:d]
		var ok bool
		narrow, ok = ciCompose(dst, step, power, narrow)
		if !ok {
			return false
		}
		power = dst
		bank = 1 - bank
	}
	for {
		if periods&1 != 0 && !ciApply(x, power, narrow) {
			return false
		}
		periods >>= 1
		if periods == 0 {
			return true
		}
		dst := rows[bank][:d]
		var ok bool
		narrow, ok = ciCompose(dst, power, power, narrow)
		if !ok {
			return false
		}
		power = dst
		bank = 1 - bank
	}
}

// If a matrix outgrew the state, check a bounded number of actual
// displacements. For F(v) = A*v+b, successive differences obey D' = A*D.
// Thus D[i] == D[j] proves repetition from i with stride j-i.
func ciPeriodic(x []int64, schedule [][][]int64, periods int64) bool {
	var points, delta [17][16]int64
	for j := range points {
		copy(points[j][:], x)
		if !ciWalk(x, schedule, int64(len(schedule))) {
			return false
		}
		if int64(j+1) == periods {
			return true
		}
		for k, v := range x {
			var ok bool
			delta[j][k], ok = ciSubtract(v, points[j][k])
			if !ok {
				return false
			}
		}
		for i := 0; i < j; i++ {
			if delta[i] != delta[j] {
				continue
			}
			count, stride := periods-int64(i), int64(j-i)
			base := i + int(count%stride)
			for k := range x {
				shift, ok := ciSubtract(points[j][k], points[i][k])
				if !ok {
					return false
				}
				x[k], ok = ciAccumulate(points[base][k], count/stride, shift)
				if !ok {
					return false
				}
			}
			return true
		}
	}
	return false
}

// Try returns an exact state or nil, false when checks require a wider engine.
func Try(state []int64, schedule [][][]int64, ticks int64) ([]int64, bool) {
	x := slices.Clone(state)
	p := int64(len(schedule))
	if ticks <= 16 || ticks <= 2*p {
		if ciWalk(x, schedule, ticks) {
			return x, true
		}
		return nil, false
	}
	periods := ticks / p
	if !ciOrbit(x, schedule, periods) && !ciPower(x, schedule, periods) {
		// Matrix entries can outgrow a bounded trajectory.
		copy(x, state)
		if ticks <= 256 {
			if ciWalk(x, schedule, ticks) {
				return x, true
			}
			return nil, false
		}
		if !ciPeriodic(x, schedule, periods) {
			return nil, false
		}
	}
	if !ciWalk(x, schedule, ticks%p) {
		return nil, false
	}
	return x, true
}
