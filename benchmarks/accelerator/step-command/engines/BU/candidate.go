package engine

const (
	lowest  int64 = -1 << 63
	highest int64 = 1<<63 - 1
)

type counters [16]int64
type transform [16][17]int64

func add(x, y int64) (int64, bool) {
	if (y > 0 && x > highest-y) || (y < 0 && x < lowest-y) {
		return 0, false
	}
	return x + y, true
}

func subtract(x, y int64) (int64, bool) {
	if (y > 0 && x < lowest+y) || (y < 0 && x > highest+y) {
		return 0, false
	}
	return x - y, true
}

// Both arguments are nonzero. Never divide the most negative integer by -1.
func productFits(a, b int64) bool {
	if a > 0 {
		if b > 0 {
			return a <= highest/b
		}
		return b >= lowest/a
	}
	if b > 0 {
		return a >= lowest/b
	}
	return a >= highest/b
}

// Include a*b in s. For unit factors, operate directly on the accumulator.
func include(s, a, b int64) (int64, bool) {
	switch {
	case a == 0 || b == 0:
		return s, true
	case a == 1:
		return add(s, b)
	case a == -1:
		return subtract(s, b)
	case b == 1:
		return add(s, a)
	case b == -1:
		return subtract(s, a)
	}
	// Two signed 32-bit factors have a product of magnitude at most 2^62.
	if a < -1<<31 || a >= 1<<31 || b < -1<<31 || b >= 1<<31 {
		if !productFits(a, b) {
			return 0, false
		}
	}
	return add(s, a*b)
}

func field(row []int64, x *counters, d int) (int64, bool) {
	s := row[d]
	for j, a := range row[:d] {
		if a == 0 {
			continue
		}
		var ok bool
		s, ok = include(s, a, x[j])
		if !ok {
			return 0, false
		}
	}
	return s, true
}

func walk(x *counters, steps [][][]int64, d int) bool {
	var next counters
	for _, step := range steps {
		for i, row := range step {
			v, ok := field(row, x, d)
			if !ok {
				return false
			}
			next[i] = v
		}
		*x = next
	}
	return true
}

// For a block of k periods, let v = x[k]-x[0]. If the next period
// gives x[k+1] = x[1]+v then the period's linear part fixes v.
// Consequently x[q*k+r] = x[r]+q*v for every q and r.
func progression(trace *[5]counters, d, k int, periods int64) (counters, bool) {
	blocks, rest := periods/int64(k), periods%int64(k)
	half := blocks / 2
	var result counters
	for i := 0; i < d; i++ {
		delta, ok := subtract(trace[k][i], trace[0][i])
		if !ok {
			return counters{}, false
		}
		predicted, ok := add(trace[1][i], delta)
		if !ok || predicted != trace[k+1][i] {
			return counters{}, false
		}
		// A single product could exceed the range by the initial offset.
		middle, ok := include(trace[rest][i], half, delta)
		if !ok {
			return counters{}, false
		}
		result[i], ok = include(middle, blocks-half, delta)
		if !ok {
			return counters{}, false
		}
	}
	return result, true
}

// Compose one output row of the outer map with the entire inner map.
// The destination always belongs to the other matrix buffer.
func composeRow(dst *[17]int64, outer []int64, inner *transform, d int) bool {
	j := 0
	for j < d && outer[j] == 0 {
		j++
	}
	if j < d && outer[j] == 1 {
		// Copies, permutations and translations often need only this row.
		copy(dst[:d], inner[j][:d])
		v, ok := add(outer[d], inner[j][d])
		if !ok {
			return false
		}
		dst[d] = v
		j++
	} else {
		clear(dst[:d])
		dst[d] = outer[d]
	}
	for ; j < d; j++ {
		a := outer[j]
		if a == 0 {
			continue
		}
		for k, b := range inner[j][:d+1] {
			if b == 0 {
				continue
			}
			v, ok := include(dst[k], a, b)
			if !ok {
				return false
			}
			dst[k] = v
		}
	}
	return true
}

func powerPeriods(x *counters, schedule [][][]int64, d int, remaining int64) bool {
	var a, b transform
	cur, next := &a, &b
	for i, row := range schedule[0] {
		copy(cur[i][:], row)
	}
	for _, step := range schedule[1:] {
		for i, row := range step {
			if !composeRow(&next[i], row, cur, d) {
				return false
			}
		}
		cur, next = next, cur
	}

	for remaining > 0 {
		if remaining&1 != 0 {
			var y counters
			for i := 0; i < d; i++ {
				v, ok := field(cur[i][:], x, d)
				if !ok {
					return false
				}
				y[i] = v
			}
			if y == *x {
				// The same state is fixed by all higher powers.
				return true
			}
			*x = y
		}
		remaining >>= 1
		if remaining == 0 {
			break
		}
		for i := 0; i < d; i++ {
			if !composeRow(&next[i], cur[i][:], cur, d) {
				return false
			}
		}
		cur, next = next, cur
	}
	return true
}

func wholePeriods(x *counters, schedule [][][]int64, d int, periods int64) bool {
	if periods > 4 {
		var trace [5]counters
		trace[0] = *x
		for h := 1; h <= 4; h++ {
			if !walk(x, schedule, d) {
				return false
			}
			if *x == trace[h-1] {
				return true
			}
			if *x == trace[0] {
				*x = trace[periods%int64(h)]
				return true
			}
			trace[h] = *x
			if h >= 2 {
				if last, ok := progression(&trace, d, h-1, periods); ok {
					*x = last
					return true
				}
			}
		}
		periods -= 4
		if periods > 4 {
			if powerPeriods(x, schedule, d, periods) {
				return true
			}
			// A matrix can overflow on directions unused by this state.
			// Retry literally only for a bounded number of individual steps.
			if periods > 128/int64(len(schedule)) {
				return false
			}
			*x = trace[4]
		}
	}
	for i := int64(0); i < periods; i++ {
		if !walk(x, schedule, d) {
			return false
		}
	}
	return true
}

// Try advances a valid schedule exactly or declines if arithmetic exceeds
// the checked machine range. No input storage is changed or returned.
func Try(state []int64, schedule [][][]int64, ticks int64) ([]int64, bool) {
	d := len(state)
	p := int64(len(schedule))
	periods, tail := ticks/p, ticks%p
	var x counters
	copy(x[:], state)
	if !wholePeriods(&x, schedule, d, periods) {
		return nil, false
	}
	if !walk(&x, schedule[:tail], d) {
		return nil, false
	}
	out := make([]int64, d)
	copy(out, x[:d])
	return out, true
}
