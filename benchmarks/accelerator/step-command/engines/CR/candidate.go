// Package engine advances a periodic sequence of simultaneous affine updates.
package engine

const (
	low         int64 = -1 << 63
	high        int64 = 1<<63 - 1
	narrowLimit int64 = 1 << 29
	probes            = 6
)

type vector [16]int64

func add(x, y int64) (int64, bool) {
	if (y > 0 && x > high-y) || (y < 0 && x < low-y) {
		return 0, false
	}
	return x + y, true
}

func sub(x, y int64) (int64, bool) {
	if (y > 0 && x < low+y) || (y < 0 && x > high+y) {
		return 0, false
	}
	return x - y, true
}

// madd excludes overflow before each operation, including MinInt64 times -1.
func madd(sum, a, b int64) (int64, bool) {
	switch a {
	case 0:
		return sum, true
	case 1:
		return add(sum, b)
	case -1:
		return sub(sum, b)
	}
	switch b {
	case 0:
		return sum, true
	case 1:
		return add(sum, a)
	case -1:
		return sub(sum, a)
	}
	if a > 0 {
		if (b > 0 && a > high/b) || (b < 0 && b < low/a) {
			return 0, false
		}
	} else if (b > 0 && a < low/b) || (b < 0 && a < high/b) {
		return 0, false
	}
	return add(sum, a*b)
}

func narrow(row []int64) bool {
	for _, value := range row {
		if value < -narrowLimit || value > narrowLimit {
			return false
		}
	}
	return true
}

// With both inputs narrow, 16 products plus the bias cost at most 2^62 + 2^29.
func apply(x *vector, op [][]int64, small bool) bool {
	n := len(op)
	var next vector
	if small && narrow(x[:n]) {
		for i, row := range op {
			sum := row[n]
			for j, a := range row[:n] {
				sum += a * x[j]
			}
			next[i] = sum
		}
	} else {
		for i, row := range op {
			sum := row[n]
			for j, a := range row[:n] {
				if a != 0 {
					var ok bool
					sum, ok = madd(sum, a, x[j])
					if !ok {
						return false
					}
				}
			}
			next[i] = sum
		}
	}
	*x = next
	return true
}

func literal(x *vector, schedule [][][]int64) bool {
	for _, step := range schedule {
		if !apply(x, step, true) { // Input coefficients are at most a million.
			return false
		}
	}
	return true
}

// compose writes left after right. The destination aliases neither input.
// Its first return value describes the output size, the second reports success.
func compose(dst, left, right [][]int64, small bool) (bool, bool) {
	n := len(left)
	outSmall := true
	for i, row := range left {
		out := dst[i]
		clear(out)
		out[n] = row[n]
		for k, a := range row[:n] {
			if a == 0 {
				continue
			}
			if small {
				for j, b := range right[k] {
					out[j] += a * b
				}
			} else {
				for j, b := range right[k] {
					if b != 0 {
						var ok bool
						out[j], ok = madd(out[j], a, b)
						if !ok {
							return false, false
						}
					}
				}
			}
		}
		outSmall = outSmall && narrow(out)
	}
	return outSmall, true
}

// Reuse the first input step as the initial power and alternate two destinations.
func power(x *vector, schedule [][][]int64, count int64) bool {
	current := schedule[0]
	n := len(current)
	var storage [2][16][17]int64
	var rows [2][16][]int64
	for b := range rows {
		for i := 0; i < n; i++ {
			rows[b][i] = storage[b][i][:n+1]
		}
	}
	next := 0
	small := true
	for _, step := range schedule[1:] {
		dst := rows[next][:n]
		var ok bool
		small, ok = compose(dst, step, current, small)
		if !ok {
			return false
		}
		current = dst
		next ^= 1
	}
	for {
		if count&1 != 0 && !apply(x, current, small) {
			return false
		}
		count >>= 1
		if count == 0 {
			return true
		}
		dst := rows[next][:n]
		var ok bool
		small, ok = compose(dst, current, current, small)
		if !ok {
			// A large unused direction may prevent squaring. All remaining
			// exponents are multiples of this power, so a fixed state suffices.
			test := *x
			return apply(&test, current, false) && test == *x
		}
		current = dst
		next ^= 1
	}
}

// Equal consecutive second differences remain equal under the linear part.
// Here x is the third image and moves[2] is its incoming displacement.
func quadratic(x *vector, moves *[probes]vector, n int, count int64) bool {
	if count >= 1<<32 { // The triangular number would exceed MaxInt64.
		return false
	}
	a, b := count, count+1
	if a&1 == 0 {
		a /= 2
	} else {
		b /= 2
	}
	pairs := a * b
	next := *x
	for k := 0; k < n; k++ {
		first, ok1 := sub(moves[1][k], moves[0][k])
		second, ok2 := sub(moves[2][k], moves[1][k])
		if !ok1 || !ok2 || first != second {
			return false
		}
		base, ok := madd(x[k], count, moves[2][k])
		if !ok {
			return false
		}
		next[k], ok = madd(base, pairs, second)
		if !ok {
			return false
		}
	}
	*x = next
	return true
}

// Probe only full periods, all starting in the same phase. A failed shortcut
// leaves x at the last exact sample and returns the remaining period count.
func observe(x *vector, schedule [][][]int64, count int64) (int64, bool) {
	n := len(schedule[0])
	var moves [probes]vector
	for i := 0; i < probes; i++ {
		before := *x
		if !literal(x, schedule) {
			return 0, false
		}
		count--
		if *x == before {
			return 0, true
		}
		for k := 0; k < n; k++ {
			var ok bool
			moves[i][k], ok = sub(x[k], before[k])
			if !ok {
				return count, true
			}
		}
		for j := i - 1; j >= 0; j-- {
			if moves[j] != moves[i] {
				continue
			}
			// Subsequent displacements repeat this whole block.
			span := int64(i - j)
			cycles := count / span
			next := *x
			for k := 0; k < n; k++ {
				var shift int64
				var ok bool
				for h := j; h < i; h++ {
					shift, ok = add(shift, moves[h][k])
					if !ok {
						return count, true
					}
				}
				next[k], ok = madd(x[k], cycles, shift)
				if !ok {
					return count, true
				}
			}
			*x = next
			return count % span, true
		}
		if i == 2 && quadratic(x, &moves, n, count) {
			return 0, true
		}
	}
	return count, true
}

// Try returns new exact fields for valid inputs, or nil and false on checked
// arithmetic failure. No matrix is built for a short or predictable trajectory.
func Try(state []int64, schedule [][][]int64, ticks int64) ([]int64, bool) {
	var x vector
	copy(x[:], state)
	period := int64(len(schedule))
	full, tail := ticks/period, ticks%period
	if ticks > 32 && full > probes {
		var ok bool
		full, ok = observe(&x, schedule, full)
		if !ok {
			return nil, false
		}
		// One dense composition alone costs roughly n vector applications.
		if full > max(probes, int64(len(state))) {
			saved := x
			if power(&x, schedule, full) {
				full = 0
			} else if full <= 256/period {
				// Small bounded states need not have bounded matrix entries.
				x = saved
			} else {
				return nil, false
			}
		}
	}
	for ; full > 0; full-- {
		if !literal(&x, schedule) {
			return nil, false
		}
	}
	if !literal(&x, schedule[:tail]) {
		return nil, false
	}
	return x[:len(state):len(state)], true
}
