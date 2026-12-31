package engine

const (
	low64        int64 = -1 << 63
	high64       int64 = 1<<63 - 1
	probePeriods       = 9
)

type checkedVector [16]int64

func subtract64(a, b int64) (int64, bool) {
	if b > 0 && a < low64+b || b < 0 && a > high64+b {
		return 0, false
	}
	return a - b, true
}

func addProduct64(s, a, b int64) (int64, bool) {
	if a == 0 || b == 0 {
		return s, true
	}
	if a == -1 {
		return subtract64(s, b)
	}
	if b == -1 {
		return subtract64(s, a)
	}
	// Two factors of magnitude at most 2^31 always fit. For larger
	// factors choose a division that cannot form MinInt64 / -1.
	const lim = 1 << 31
	if a != 1 && (a < -lim || a > lim || b < -lim || b > lim) {
		switch {
		case a > 0:
			if b > 0 && b > high64/a || b < 0 && b < low64/a {
				return 0, false
			}
		case b > 0:
			if a < low64/b {
				return 0, false
			}
		default:
			if a < high64/b {
				return 0, false
			}
		}
	}
	p := a * b
	if p > 0 && s > high64-p || p < 0 && s < low64-p {
		return 0, false
	}
	return s + p, true
}

func advanceRows(x *checkedVector, rows [][]int64, original bool) bool {
	d := len(rows)
	// Original rows have magnitude at most 10^6 in each slot.
	// 16 * 10^6 * 2^39 + 10^6 fits, even without cancellation.
	if original {
		for _, v := range x[:d] {
			if v < -(1<<39) || v > 1<<39 {
				original = false
				break
			}
		}
	}
	var next checkedVector
	for i, row := range rows {
		s := row[d]
		if original {
			for j, a := range row[:d] {
				s += a * x[j]
			}
		} else {
			for j, a := range row[:d] {
				if a != 0 {
					var ok bool
					s, ok = addProduct64(s, a, x[j])
					if !ok {
						return false
					}
				}
			}
		}
		next[i] = s
	}
	*x = next
	return true
}

func literalSteps(x *checkedVector, steps [][][]int64) bool {
	for _, rows := range steps {
		if !advanceRows(x, rows, true) {
			return false
		}
	}
	return true
}

// If a difference repeats, so do all following differences under the
// linear part of the same period. A failed probe leaves x unchanged.
func tryPeriodDrift(x *checkedVector, steps [][][]int64, q int64) bool {
	d := len(steps[0])
	var states, changes [probePeriods]checkedVector
	now := *x
	for i := range states {
		states[i] = now
		if !literalSteps(&now, steps) {
			return false
		}
		if now == states[i] {
			*x = now
			return true
		}
		for k := 0; k < d; k++ {
			change, ok := subtract64(now[k], states[i][k])
			if !ok {
				return false
			}
			changes[i][k] = change
		}
		for j := 0; j < i; j++ {
			if changes[i] != changes[j] {
				continue
			}
			width, left := int64(i-j), q-int64(j)
			result := states[j+int(left%width)]
			for k := 0; k < d; k++ {
				shift, ok := subtract64(states[i][k], states[j][k])
				if !ok {
					return false
				}
				result[k], ok = addProduct64(result[k], left/width, shift)
				if !ok {
					return false
				}
			}
			*x = result
			return true
		}
	}
	return false
}

// Write after(before(x)) into a disjoint buffer, including its translation.
func fuseRows(dst, after, before [][]int64) bool {
	d := len(after)
	for i, row := range after {
		out := dst[i]
		clear(out[:d])
		out[d] = row[d]
		for j, a := range row[:d] {
			if a == 0 {
				continue
			}
			for k, b := range before[j] {
				if b != 0 {
					v, ok := addProduct64(out[k], a, b)
					if !ok {
						return false
					}
					out[k] = v
				}
			}
		}
	}
	return true
}

func powerPeriods(x *checkedVector, steps [][][]int64, q int64) bool {
	d := len(steps[0])
	var storage [2][16][17]int64
	var views [2][16][]int64
	for b := range views {
		for i := 0; i < d; i++ {
			views[b][i] = storage[b][i][:d+1]
		}
	}
	current, free := steps[0], 0
	for _, step := range steps[1:] {
		next := views[free][:d]
		if !fuseRows(next, step, current) {
			return false
		}
		current, free = next, 1-free
	}
	for {
		if q&1 != 0 && !advanceRows(x, current, false) {
			return false
		}
		q >>= 1
		if q == 0 {
			return true
		}
		next := views[free][:d]
		if !fuseRows(next, current, current) {
			return false
		}
		current, free = next, 1-free
	}
}

// Try returns an exact signed result or declines for the wider engine.
func Try(state []int64, schedule [][][]int64, ticks int64) ([]int64, bool) {
	var x checkedVector
	copy(x[:], state)
	period := int64(len(schedule))
	q, tail := ticks/period, ticks%period
	if q <= probePeriods {
		for i := int64(0); i < q; i++ {
			if !literalSteps(&x, schedule) {
				return nil, false
			}
		}
	} else if !tryPeriodDrift(&x, schedule, q) && !powerPeriods(&x, schedule, q) {
		return nil, false
	}
	if !literalSteps(&x, schedule[:tail]) {
		return nil, false
	}
	return append([]int64(nil), x[:len(state)]...), true
}
