// Package engine advances a periodic sequence of simultaneous affine updates.
package engine

const (
	fields        = 16
	minWord int64 = -1 << 63
	maxWord int64 = 1<<63 - 1
)

type transform [fields][fields + 1]int64

func add(a, b int64) (int64, bool) {
	if b > 0 && a > maxWord-b || b < 0 && a < minWord-b {
		return 0, false
	}
	return a + b, true
}

func sub(a, b int64) (int64, bool) {
	if b > 0 && a < minWord+b || b < 0 && a > maxWord+b {
		return 0, false
	}
	return a - b, true
}

func productFits(a, b int64) bool {
	if a > 0 {
		if b > 0 {
			return a <= maxWord/b
		}
		return b >= minWord/a
	}
	if a < 0 {
		if b > 0 {
			return a >= minWord/b
		}
		if b < 0 {
			return a >= maxWord/b
		}
	}
	return true
}

// Check before multiplying. In particular -1 times the minimum word can
// sometimes be folded into the accumulator without ever taking its negation.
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
	if (a < -1<<31 || a >= 1<<31 || b < -1<<31 || b >= 1<<31) && !productFits(a, b) {
		return 0, false
	}
	return add(sum, a*b)
}

// A failed partial sum need not imply a wide final value. Recompute only
// such dot products in five fixed signed accumulators, then narrow exactly.
type wideSum [5]int64

const digitBits = 28
const radix int64 = 1 << digitBits
const mask = radix - 1

func (s *wideSum) put(a, b int64) {
	x0, x1, x2 := a&mask, (a>>digitBits)&mask, a>>(2*digitBits)
	y0, y1, y2 := b&mask, (b>>digitBits)&mask, b>>(2*digitBits)
	s[0] += x0 * y0
	s[1] += x0*y1 + x1*y0
	s[2] += x0*y2 + x1*y1 + x2*y0
	s[3] += x1*y2 + x2*y1
	s[4] += x2 * y2
}

func (s *wideSum) word() (int64, bool) {
	// At most 17 products, hence at most 51 terms below 2^56 per
	// accumulator. The signed top input digits are in [-128,127].
	d1 := s[1] + (s[0] >> digitBits)
	d2 := s[2] + (d1 >> digitBits)
	high := s[4]*radix + s[3] + (d2 >> digitBits)
	top := d2 & mask
	if high == -1 {
		top -= radix
	} else if high != 0 {
		return 0, false
	}
	if top < -128 || top > 127 {
		return 0, false
	}
	return (top*radix+(d1&mask))*radix + (s[0] & mask), true
}

func dot(row, values []int64) (int64, bool) {
	result := row[len(values)]
	for j, x := range values {
		if row[j] == 0 {
			continue
		}
		v, ok := accumulate(result, row[j], x)
		if !ok {
			var s wideSum
			s.put(1, row[len(values)])
			for k, y := range values {
				s.put(row[k], y)
			}
			return s.word()
		}
		result = v
	}
	return result, true
}

// The literal coefficients are bounded by one million. Even sixteen
// products with fields of this size plus one offset fit int64.
func small(v []int64) bool {
	for _, x := range v {
		if x < -500000000000 || x > 500000000000 {
			return false
		}
	}
	return true
}

// A raw schedule step always reads a snapshot. Small fixed dimensions
// can keep the whole snapshot in locals instead of copying a result vector.
func raw(v []int64, steps [][][]int64) bool {
	var next [fields]int64
	n := len(v)
	for _, step := range steps {
		if small(v) {
			switch n {
			case 1:
				v[0] = step[0][1] + v[0]*step[0][0]
				continue
			case 2:
				x, y := v[0], v[1]
				for i, r := range step {
					v[i] = r[2] + r[0]*x + r[1]*y
				}
				continue
			case 3:
				x, y, z := v[0], v[1], v[2]
				for i, r := range step {
					v[i] = r[3] + r[0]*x + r[1]*y + r[2]*z
				}
				continue
			case 4:
				a, b, c, d := v[0], v[1], v[2], v[3]
				for i, r := range step {
					v[i] = r[4] + r[0]*a + r[1]*b + r[2]*c + r[3]*d
				}
				continue
			}
			for i, r := range step {
				sum := r[n]
				for j, x := range v {
					sum += r[j] * x
				}
				next[i] = sum
			}
		} else {
			for i, r := range step {
				sum, ok := dot(r, v)
				if !ok {
					return false
				}
				next[i] = sum
			}
		}
		copy(v, next[:n])
	}
	return true
}

// Compose row after before. The translation column receives row[n] too.
func composeRow(out, row []int64, before *transform, n int) bool {
	clear(out[:n])
	out[n] = row[n]
	for k, factor := range row[:n] {
		if factor == 0 {
			continue
		}
		for j, y := range before[k][:n+1] {
			if y == 0 {
				continue
			}
			z, ok := accumulate(out[j], factor, y)
			if !ok {
				return retryRow(out, row, before, n)
			}
			out[j] = z
		}
	}
	return true
}

func retryRow(out, row []int64, before *transform, n int) bool {
	for j := 0; j <= n; j++ {
		var sum wideSum
		if j == n {
			sum.put(1, row[n])
		}
		for k, a := range row[:n] {
			sum.put(a, before[k][j])
		}
		v, ok := sum.word()
		if !ok {
			return false
		}
		out[j] = v
	}
	return true
}

// First form a whole period in chronological order. Then apply its
// binary powers from low to high, omitting the unused final square.
func power(v []int64, schedule [][][]int64, count int64) bool {
	n := len(v)
	var a, b transform
	current, work := &a, &b
	for i, r := range schedule[0] {
		copy(current[i][:n+1], r)
	}
	for _, step := range schedule[1:] {
		for i, r := range step {
			if !composeRow(work[i][:], r, current, n) {
				return false
			}
		}
		current, work = work, current
	}
	var next [fields]int64
	for count > 0 {
		if count&1 != 0 {
			unchanged := true
			for i, x := range v {
				y, ok := dot(current[i][:], v)
				if !ok {
					return false
				}
				next[i] = y
				if y != x {
					unchanged = false
				}
			}
			if unchanged {
				return true
			}
			copy(v, next[:n])
		}
		count >>= 1
		if count == 0 {
			break
		}
		for i := 0; i < n; i++ {
			if !composeRow(work[i][:], current[i][:], current, n) {
				return false
			}
		}
		current, work = work, current
	}
	return true
}

// Write initial + a*first + b*second. A wide retry allows cancellation
// even if a coefficient times a difference falls outside one word.
func project(v, initial []int64, first, second *[fields]int64, a, b int64) bool {
	for i, x := range initial {
		y, ok := accumulate(x, a, first[i])
		if ok && b != 0 {
			y, ok = accumulate(y, b, second[i])
		}
		if !ok {
			var sum wideSum
			sum.put(1, x)
			sum.put(a, first[i])
			sum.put(b, second[i])
			y, ok = sum.word()
			if !ok {
				return false
			}
		}
		v[i] = y
	}
	return true
}

// For one period F(x) = Ax+c, successive displacements satisfy d[k+1] = A d[k].
// An equality between entire displacements therefore persists under every
// further power of A. Three samples can also prove constant second differences.
func forecast(v, initial []int64, schedule [][][]int64, count int64) bool {
	var d [3][fields]int64
	for k := range d {
		copy(d[k][:], v)
		if !raw(v, schedule) {
			return false
		}
		if count == int64(k+1) {
			return true
		}
		fixed := true
		for i, y := range v {
			change, ok := sub(y, d[k][i])
			if !ok {
				return false
			}
			d[k][i] = change
			if change != 0 {
				fixed = false
			}
		}
		if fixed {
			return true
		}
		if k == 1 && d[0] == d[1] {
			return project(v, initial, &d[0], &d[1], count, 0)
		}
	}
	if d[2] == d[0] {
		return project(v, initial, &d[0], &d[1], (count+1)/2, count/2)
	}
	if d[2] == d[1] {
		return project(v, initial, &d[0], &d[1], 1, count-1)
	}
	for i := range v {
		left, ok := sub(d[1][i], d[0][i])
		right, also := sub(d[2][i], d[1][i])
		if !ok || !also || left != right {
			return false
		}
	}
	// Sum d[0] + k*(d[1]-d[0]) for k in [0,count).
	a, b := count, count-1
	if a&1 == 0 {
		a /= 2
	} else {
		b /= 2
	}
	if !productFits(a, b) {
		return false
	}
	pairs := a * b
	return project(v, initial, &d[0], &d[1], count-pairs, pairs)
}

// Callers bound literal replay to at most 256 individual steps.
func replay(v []int64, schedule [][][]int64, count int64) bool {
	for ; count > 0; count-- {
		if !raw(v, schedule) {
			return false
		}
	}
	return true
}

// Try advances valid schedules, returning nil, false when checked machine
// arithmetic cannot establish an exact result. Inputs remain unmodified.
func Try(state []int64, schedule [][][]int64, ticks int64) ([]int64, bool) {
	v := make([]int64, len(state))
	copy(v, state)
	period := int64(len(schedule))
	count, tail := ticks/period, ticks%period
	if count != 0 {
		direct := ticks <= 16 || count <= 2
		var ok bool
		if direct {
			ok = replay(v, schedule, count)
		} else {
			ok = forecast(v, state, schedule, count)
		}
		if !ok {
			copy(v, state)
			if !power(v, schedule, count) {
				// A large coefficient can multiply an unused field. For a
				// bounded run try the actual trajectory before declining.
				if direct || ticks > 256 {
					return nil, false
				}
				copy(v, state)
				if !replay(v, schedule, count) {
					return nil, false
				}
			}
		}
	}
	if tail != 0 && !raw(v, schedule[:tail]) {
		return nil, false
	}
	return v, true
}
