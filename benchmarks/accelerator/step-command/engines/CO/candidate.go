package engine

const (
	high = int64(1<<63 - 1)
	low  = -high - 1
)

type vector [16]int64
type linear [16]vector

func add(a, b int64) (int64, bool) {
	if (b > 0 && a > high-b) || (b < 0 && a < low-b) {
		return 0, false
	}
	return a + b, true
}

func sub(a, b int64) (int64, bool) {
	if (b > 0 && a < low+b) || (b < 0 && a > high+b) {
		return 0, false
	}
	return a - b, true
}

// Check each operation before evaluating it, including the case b == low.
func accumulate(sum, a, b int64) (int64, bool) {
	switch a {
	case 0:
		return sum, true
	case 1:
		return add(sum, b)
	case -1:
		return sub(sum, b)
	}
	if b == 0 {
		return sum, true
	}
	const small = 1 << 31
	if a < -small || a > small || b < -small || b > small {
		// Neither divisor below can be zero or minus one.
		if a > 0 {
			if b > high/a || b < low/a {
				return 0, false
			}
		} else if b > low/a || b < high/a {
			return 0, false
		}
	}
	return add(sum, a*b)
}

func walk(x *vector, steps [][][]int64) bool {
	var y vector
	for _, step := range steps {
		n := len(step)
		// Even 16 products of 10^6 by 2^39 plus the bias fit.
		small := true
		for _, v := range x[:n] {
			if v < -(1<<39) || v > 1<<39 {
				small = false
				break
			}
		}
		for i, row := range step {
			sum := row[n]
			if small {
				for j, a := range row[:n] {
					sum += a * x[j]
				}
			} else {
				for j, a := range row[:n] {
					var ok bool
					sum, ok = accumulate(sum, a, x[j])
					if !ok {
						return false
					}
				}
			}
			y[i] = sum
		}
		*x = y
	}
	return true
}

func difference(y, x *vector, n int) (vector, bool) {
	var d vector
	for i := 0; i < n; i++ {
		var ok bool
		d[i], ok = sub(y[i], x[i])
		if !ok {
			return vector{}, false
		}
	}
	return d, true
}

func shift(x, d *vector, n int, copies int64) bool {
	for i := 0; i < n; i++ {
		var ok bool
		x[i], ok = accumulate(x[i], copies, d[i])
		if !ok {
			return false
		}
	}
	return true
}

// The change between increments follows the same linear map as the
// increments. Two equal changes therefore certify a constant acceleration.
func progression(x, d, prev, before *vector, n int, count int64) bool {
	a, ok := difference(d, prev, n)
	if !ok {
		return false
	}
	last, ok := difference(prev, before, n)
	if !ok || last != a {
		return false
	}
	// Halve the even factor before forming count*(count-1)/2.
	pairs, ok := accumulate(0, count/2, count-1+count%2)
	y := *x
	if !ok || !shift(&y, d, n, count) || !shift(&y, &a, n, pairs) {
		return false
	}
	*x = y
	return true
}

// Write one row of a matrix product into a separate scratch matrix.
func productRow(out *vector, row []int64, right *linear) bool {
	n := len(row)
	empty := true
	for k, a := range row {
		if a == 0 {
			continue
		}
		if empty {
			empty = false
			if a == 1 {
				copy(out[:n], right[k][:n])
				continue
			}
			clear(out[:n])
		}
		for j, b := range right[k][:n] {
			var ok bool
			out[j], ok = accumulate(out[j], a, b)
			if !ok {
				return false
			}
		}
	}
	if empty {
		clear(out[:n])
	}
	return true
}

func project(m *linear, d *vector, n int) (vector, bool) {
	var y vector
	for i := 0; i < n; i++ {
		var sum int64
		for j, a := range m[i][:n] {
			if a == 0 {
				continue
			}
			var ok bool
			sum, ok = accumulate(sum, a, d[j])
			if !ok {
				return vector{}, false
			}
		}
		y[i] = sum
	}
	return y, true
}

// At the current cursor x, d is the displacement of one stride and m
// is its linear part. The next displacement is m*d, with no bias term.
func doubleStrides(x *vector, d vector, schedule [][][]int64, count int64) bool {
	n := len(schedule[0])
	var a, b linear
	m, tmp := &a, &b
	for i, row := range schedule[0] {
		copy(m[i][:n], row[:n])
	}
	for _, step := range schedule[1:] {
		for i, row := range step {
			if !productRow(&tmp[i], row[:n], m) {
				return false
			}
		}
		m, tmp = tmp, m
	}

	for count > 1 {
		next, ok := project(m, &d, n)
		if !ok {
			return false
		}
		if next == d {
			return shift(x, &d, n, count)
		}
		if next == (vector{}) {
			return shift(x, &d, n, 1)
		}
		if count&1 != 0 {
			if !shift(x, &d, n, 1) {
				return false
			}
			d = next
			next, ok = project(m, &d, n)
			if !ok {
				return false
			}
		}
		// The new stride combines two successive displacements.
		if !shift(&d, &next, n, 1) {
			return false
		}
		if d == (vector{}) {
			return true
		}
		count /= 2
		if count > 1 {
			for i := 0; i < n; i++ {
				if !productRow(&tmp[i], m[i][:n], m) {
					return false
				}
			}
			m, tmp = tmp, m
		}
	}
	return shift(x, &d, n, 1)
}

func periods(x *vector, schedule [][][]int64, count int64) bool {
	n := len(schedule[0])
	var states, changes [5]vector
	for i := range states {
		states[i] = *x
		y := *x
		if !walk(&y, schedule) {
			return false
		}
		if y == *x || int64(i+1) == count {
			*x = y
			return true
		}
		d, ok := difference(&y, x, n)
		if !ok {
			return false
		}
		// Equal differences imply identical future differences. A full
		// lap translates every stored phase by states[i] - states[j].
		for j := i - 1; j >= 0; j-- {
			if changes[j] != d {
				continue
			}
			lap, ok := difference(x, &states[j], n)
			if !ok {
				return false
			}
			copies, width := count-int64(j), int64(i-j)
			*x = states[j+int(copies%width)]
			return shift(x, &lap, n, copies/width)
		}
		if i >= 2 && progression(x, &d, &changes[i-1], &changes[i-2], n, count-int64(i)) {
			return true
		}
		if i+1 == len(states) {
			return doubleStrides(x, d, schedule, count-int64(i))
		}
		changes[i] = d
		*x = y
	}
	return false
}

// Try advances valid inputs exactly or declines before an unsafe operation.
func Try(state []int64, schedule [][][]int64, ticks int64) ([]int64, bool) {
	var x vector
	copy(x[:], state)
	p := int64(len(schedule))
	q := ticks / p
	if ticks > 16 && q > 2 {
		if periods(&x, schedule, q) {
			q = 0
		} else if ticks > 128 {
			return nil, false
		} else {
			// On a short run the states can fit even if a matrix overflowed.
			copy(x[:], state)
		}
	}
	for ; q > 0; q-- {
		if !walk(&x, schedule) {
			return nil, false
		}
	}
	if !walk(&x, schedule[:ticks%p]) {
		return nil, false
	}
	out := make([]int64, len(state))
	copy(out, x[:])
	return out, true
}
