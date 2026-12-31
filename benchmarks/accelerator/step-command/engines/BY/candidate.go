// Package engine advances a bounded affine schedule using checked signed integers.
package engine

const (
	high int64 = 1<<63 - 1
	low  int64 = -1 << 63
	// Under the input contract, every partial sum in a literal step fits
	// when the incoming coordinates are within this symmetric bound.
	literalLimit = (high - 1_000_000) / (16 * 1_000_000)
)

type vector [16]int64
type transform [16][17]int64

func difference(a, b int64) (int64, bool) {
	if (b > 0 && a < low+b) || (b < 0 && a > high+b) {
		return 0, false
	}
	return a - b, true
}

// plusProduct checks the multiplication before doing it. In particular,
// the division tests below can never encounter low divided by -1.
func plusProduct(s, a, b int64) (int64, bool) {
	if a == 0 || b == 0 {
		return s, true
	}
	if a == -1 {
		return difference(s, b)
	}
	if a != 1 && (a < -1<<31 || a > 1<<31 || b < -1<<31 || b > 1<<31) {
		if a > 0 {
			if b < low/a || b > high/a {
				return 0, false
			}
		} else {
			if b < high/a || b > low/a {
				return 0, false
			}
		}
	}
	v := a * b
	if (v > 0 && s > high-v) || (v < 0 && s < low-v) {
		return 0, false
	}
	return s + v, true
}

func dot(row []int64, x *vector, d int) (int64, bool) {
	s := row[d]
	for j, c := range row[:d] {
		if c == 0 {
			continue
		}
		var ok bool
		s, ok = plusProduct(s, c, x[j])
		if !ok {
			return 0, false
		}
	}
	return s, true
}

// A fresh destination for each step preserves simultaneous reads.
func walk(x *vector, steps [][][]int64, d int) bool {
	var y vector
	for _, step := range steps {
		bounded := true
		for _, v := range x[:d] {
			if v < -literalLimit || v > literalLimit {
				bounded = false
				break
			}
		}
		for i, row := range step {
			if bounded {
				s := row[d]
				for j, c := range row[:d] {
					s += c * x[j]
				}
				y[i] = s
			} else {
				var ok bool
				y[i], ok = dot(row, x, d)
				if !ok {
					return false
				}
			}
		}
		*x = y
	}
	return true
}

// The left operand is either one original step or a second copy of right.
// With entries bounded by 2^29, even 17 products sum to less than 2^63.
func compose(out, right *transform, step [][]int64, d int) bool {
	bounded := true
scan:
	for i := 0; i < d; i++ {
		for _, v := range right[i][:d+1] {
			if v < -1<<29 || v > 1<<29 {
				bounded = false
				break scan
			}
		}
	}
	for i := 0; i < d; i++ {
		row := right[i][:d+1]
		if step != nil {
			row = step[i]
		}
		dst := &out[i]
		*dst = [17]int64{}
		dst[d] = row[d]
		for k, c := range row[:d] {
			if c == 0 {
				continue
			}
			src := right[k][:d+1]
			if bounded {
				for j, v := range src {
					dst[j] += c * v
				}
			} else {
				for j, v := range src {
					var ok bool
					dst[j], ok = plusProduct(dst[j], c, v)
					if !ok {
						return false
					}
				}
			}
		}
	}
	return true
}

func power(x *vector, schedule [][][]int64, d int, count int64) bool {
	var first, second transform
	a, b := &first, &second
	for i, row := range schedule[0] {
		copy(a[i][:], row)
	}
	for _, step := range schedule[1:] {
		if !compose(b, a, step, d) {
			return false
		}
		a, b = b, a
	}
	for {
		if count&1 != 0 {
			var y vector
			for i := 0; i < d; i++ {
				v, ok := dot(a[i][:], x, d)
				if !ok {
					return false
				}
				y[i] = v
			}
			*x = y
		}
		count >>= 1
		if count == 0 {
			return true
		}
		if !compose(b, a, nil, d) {
			return false
		}
		a, b = b, a
	}
}

// If F(u+D)-F(u) = D for the period F, then its linear part fixes D.
// The same displacement holds at every later phase of this cycle.
func advancePeriods(x *vector, schedule [][][]int64, d int, count int64) bool {
	var prior [17]vector
	for i := range prior {
		if i == 6 && count > int64(len(prior)) {
			// Power a copy. An unused direction may grow too fast in the
			// matrix even though this particular orbit stays bounded.
			y := *x
			if power(&y, schedule, d, count-int64(i)) {
				*x = y
				return true
			}
		}
		prior[i] = *x
		if !walk(x, schedule, d) {
			return false
		}
		if int64(i+1) == count || *x == prior[i] {
			return true
		}
	candidates:
		for a := i - 1; a >= 0; a-- {
			var delta vector
			for j := 0; j < d; j++ {
				v, ok := difference(prior[i][j], prior[a][j])
				if !ok {
					continue candidates
				}
				w, ok := difference(x[j], prior[a+1][j])
				if !ok || v != w {
					continue candidates
				}
				delta[j] = v
			}
			length, remaining := int64(i-a), count-int64(a)
			y := prior[a+int(remaining%length)]
			for j := 0; j < d; j++ {
				v, ok := plusProduct(y[j], remaining/length, delta[j])
				if !ok {
					continue candidates
				}
				y[j] = v
			}
			*x = y
			return true
		}
	}
	return false
}

// Try advances ticks individual steps and declines if exactness is uncertain.
func Try(state []int64, schedule [][][]int64, ticks int64) ([]int64, bool) {
	d, period := len(state), int64(len(schedule))
	whole, tail := ticks/period, ticks%period
	var x vector
	copy(x[:], state)
	if ticks > 64 && whole > 6 {
		if advancePeriods(&x, schedule, d, whole) {
			whole = 0
		} else {
			// Short bounded trajectories may have unrepresentable powers.
			if ticks > 512 {
				return nil, false
			}
			copy(x[:], state)
		}
	}
	for ; whole > 0; whole-- {
		if !walk(&x, schedule, d) {
			return nil, false
		}
	}
	if !walk(&x, schedule[:tail], d) {
		return nil, false
	}
	return append([]int64(nil), x[:d]...), true
}
