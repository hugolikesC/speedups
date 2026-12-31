package engine

const (
	bwMax   int64 = 1<<63 - 1
	bwMin   int64 = -1 << 63
	bwLimit int64 = 1 << 29
)

type bwVector [16]int64

type bwMatrix struct {
	rows  [16][17]int64
	small bool
}

func bwAdd(a, b int64) (int64, bool) {
	if b > 0 && a > bwMax-b || b < 0 && a < bwMin-b {
		return 0, false
	}
	return a + b, true
}

func bwSub(a, b int64) (int64, bool) {
	if b > 0 && a < bwMin+b || b < 0 && a > bwMax+b {
		return 0, false
	}
	return a - b, true
}

func bwMul(a, b int64) (int64, bool) {
	if a == 0 || b == 0 {
		return 0, true
	}
	if a == 1 {
		return b, true
	}
	if b == 1 || a >= -1<<31 && a < 1<<31 && b >= -1<<31 && b < 1<<31 {
		return a * b, true
	}
	// The only negative divisor is used with bwMax, never bwMin.
	if a > 0 {
		if b > bwMax/a || b < bwMin/a {
			return 0, false
		}
	} else if b > 0 {
		if a < bwMin/b {
			return 0, false
		}
	} else if a < bwMax/b {
		return 0, false
	}
	return a * b, true
}

func bwBounded(values []int64, limit int64) bool {
	for _, v := range values {
		if v < -limit || v > limit {
			return false
		}
	}
	return true
}

func bwDot(row, x []int64, safe bool) (int64, bool) {
	s := row[len(x)]
	if safe {
		for j, a := range row[:len(x)] {
			s += a * x[j]
		}
		return s, true
	}
	for j, a := range row[:len(x)] {
		if a == 0 {
			continue
		}
		p, ok := bwMul(a, x[j])
		if !ok {
			return 0, false
		}
		s, ok = bwAdd(s, p)
		if !ok {
			return 0, false
		}
	}
	return s, true
}

// Call only for a bounded number of periods or one residual prefix.
func bwLiteral(x *bwVector, steps [][][]int64, periods int64) bool {
	for ; periods > 0; periods-- {
		for _, step := range steps {
			d := len(step)
			// Even 16 products of 10^6 by 2^39 plus 10^6 fit.
			safe := bwBounded(x[:d], 1<<39)
			var y bwVector
			for i, row := range step {
				v, ok := bwDot(row, x[:d], safe)
				if !ok {
					return false
				}
				y[i] = v
			}
			*x = y
		}
	}
	return true
}

// Compose step after m. A nil step requests m after itself.
func bwCompose(dst, m *bwMatrix, step [][]int64, d int) bool {
	// The outer rows come from m or an input step. For small m
	// each row sum is bounded by 16 * 2^58 + 2^29.
	safe := m.small
	dst.small = true
	for i := 0; i < d; i++ {
		outer := m.rows[i][:d+1]
		if step != nil {
			outer = step[i]
		}
		out := dst.rows[i][:d+1]
		clear(out)
		out[d] = outer[d]
		for k, a := range outer[:d] {
			if a == 0 {
				continue
			}
			inner := m.rows[k][:d+1]
			if safe {
				for j, b := range inner {
					out[j] += a * b
				}
				continue
			}
			for j, b := range inner {
				if b == 0 {
					continue
				}
				p, ok := bwMul(a, b)
				if !ok {
					return false
				}
				out[j], ok = bwAdd(out[j], p)
				if !ok {
					return false
				}
			}
		}
		dst.small = dst.small && bwBounded(out, bwLimit)
	}
	return true
}

func bwPower(x *bwVector, schedule [][][]int64, q int64) bool {
	d := len(schedule[0])
	var a, b bwMatrix
	m, temp := &a, &b
	m.small = true
	for i, row := range schedule[0] {
		copy(m.rows[i][:], row)
	}
	for _, step := range schedule[1:] {
		if !bwCompose(temp, m, step, d) {
			return false
		}
		m, temp = temp, m
	}
	for {
		if q&1 != 0 {
			var y bwVector
			safe := m.small && bwBounded(x[:d], bwLimit)
			for i := 0; i < d; i++ {
				v, ok := bwDot(m.rows[i][:d+1], x[:d], safe)
				if !ok {
					return false
				}
				y[i] = v
			}
			*x = y
		}
		q >>= 1
		if q == 0 {
			return true
		}
		if !bwCompose(temp, m, nil, d) {
			return false
		}
		m, temp = temp, m
	}
}

// Equality F(u)-u = F(v)-v means the linear part of F fixes v-u.
func bwSameMove(u, fu, v, fv *bwVector, d int) bool {
	for i := 0; i < d; i++ {
		a, ok := bwSub(fu[i], u[i])
		if !ok {
			return false
		}
		b, ok := bwSub(fv[i], v[i])
		if !ok || a != b {
			return false
		}
	}
	return true
}

func bwShift(x *bwVector, origin, after *bwVector, d int, laps int64) bool {
	for i := 0; i < d; i++ {
		delta, ok := bwSub(after[i], origin[i])
		if !ok {
			return false
		}
		move, ok := bwMul(delta, laps)
		if ok {
			x[i], ok = bwAdd(origin[i], move)
		} else {
			// A product just outside int64 can still fit after translation.
			half, fits := bwMul(delta, laps/2)
			if !fits {
				return false
			}
			x[i], ok = bwAdd(origin[i], half)
			if ok {
				x[i], ok = bwAdd(x[i], half)
			}
			if ok && laps&1 != 0 {
				x[i], ok = bwAdd(x[i], delta)
			}
		}
		if !ok {
			return false
		}
	}
	return true
}

func bwPeriods(x *bwVector, schedule [][][]int64, q int64) bool {
	d := len(schedule[0])
	origin := *x
	var first bwVector
	for k := int64(1); k <= 4; k++ {
		prev := *x
		if !bwLiteral(x, schedule, 1) {
			return false
		}
		if *x == prev {
			return true
		}
		if *x == origin {
			return bwLiteral(x, schedule, q%k)
		}
		if k == 1 {
			first = *x
			continue
		}
		if *x == first {
			return bwLiteral(x, schedule, (q-1)%(k-1))
		}
		if bwSameMove(&origin, &first, &prev, x, d) {
			// F^(k-1) shifts the origin by prev-origin. Every later
			// copy shifts by exactly the same vector.
			span := k - 1
			if !bwShift(x, &origin, &prev, d, q/span) {
				return false
			}
			return bwLiteral(x, schedule, q%span)
		}
	}
	return bwPower(x, schedule, q-4)
}

// Try advances a valid schedule exactly or declines on excessive growth.
func Try(state []int64, schedule [][][]int64, ticks int64) ([]int64, bool) {
	var x bwVector
	copy(x[:], state)
	p := int64(len(schedule))
	q, r := ticks/p, ticks%p
	if q <= 6 || ticks <= 16 {
		if !bwLiteral(&x, schedule, q) {
			return nil, false
		}
	} else if !bwPeriods(&x, schedule, q) {
		return nil, false
	}
	if !bwLiteral(&x, schedule[:r], 1) {
		return nil, false
	}
	result := make([]int64, len(state))
	copy(result, x[:len(state)])
	return result, true
}
