package engine

// All dimensional and tick arithmetic is bounded by the input contract.
const (
	btMax      int64 = 1<<63 - 1
	btMin      int64 = -1 << 63
	btFields         = 16
	btRawLimit       = btMax / ((btFields + 1) * 1000000)
)

// Check before multiplying. The denominator is never zero, and a
// division of the minimum signed value always has a positive denominator.
func btAddProduct(sum, a, b int64) (int64, bool) {
	if a == 0 || b == 0 {
		return sum, true
	}
	if a != 1 && b != 1 {
		switch {
		case a > 0 && b > 0:
			if a > btMax/b {
				return 0, false
			}
		case a > 0:
			if b < btMin/a {
				return 0, false
			}
		case b > 0:
			if a < btMin/b {
				return 0, false
			}
		default:
			if a < btMax/b {
				return 0, false
			}
		}
	}
	p := a * b
	if (p > 0 && sum > btMax-p) || (p < 0 && sum < btMin-p) {
		return 0, false
	}
	return sum + p, true
}

func btSubtract(a, b int64) (int64, bool) {
	if (b > 0 && a < btMin+b) || (b < 0 && a > btMax+b) {
		return 0, false
	}
	return a - b, true
}

// A vector with entries within this limit can be paired with any row or
// column of the matrix. Include the affine coordinate of magnitude one.
func btLimit(matrix [][]int64) int64 {
	magnitude := int64(1)
	for _, row := range matrix {
		for _, v := range row {
			if v > magnitude {
				magnitude = v
			} else if v < -magnitude {
				if v == btMin {
					return 0
				}
				magnitude = -v
			}
		}
	}
	return (btMax / int64(len(matrix)+1)) / magnitude
}

func btFits(values []int64, limit int64) bool {
	if limit == 0 {
		return false
	}
	for _, v := range values {
		if v < -limit || v > limit {
			return false
		}
	}
	return true
}

func btApply(dst, src []int64, matrix [][]int64, limit int64) bool {
	d := len(src)
	small := btFits(src, limit)
	for i, row := range matrix {
		total := row[d]
		if small {
			for j, v := range src {
				total += row[j] * v
			}
		} else {
			for j, v := range src {
				var ok bool
				total, ok = btAddProduct(total, row[j], v)
				if !ok {
					return false
				}
			}
		}
		dst[i] = total
	}
	return true
}

// Form left(right(x)). Each output row starts with the left offset.
func btCompose(dst, left, right [][]int64, rightLimit int64) bool {
	d := len(left)
	for i, row := range left {
		out := dst[i]
		clear(out)
		out[d] = row[d]
		small := btFits(row, rightLimit)
		for k, a := range row[:d] {
			if a == 0 {
				continue
			}
			if small {
				for j, b := range right[k] {
					out[j] += a * b
				}
			} else {
				for j, b := range right[k] {
					var ok bool
					out[j], ok = btAddProduct(out[j], a, b)
					if !ok {
						return false
					}
				}
			}
		}
	}
	return true
}

// Run a bounded number of steps using distinct read and write buffers.
func btLiteral(x []int64, schedule [][][]int64, count int64) bool {
	var work [btFields]int64
	src, dst := x, work[:len(x)]
	phase := 0
	for ; count > 0; count-- {
		if !btApply(dst, src, schedule[phase], btRawLimit) {
			return false
		}
		src, dst = dst, src
		phase++
		if phase == len(schedule) {
			phase = 0
		}
	}
	copy(x, src)
	return true
}

func btSameChange(a, b, c, d []int64) bool {
	for j := range a {
		u, ok1 := btSubtract(b[j], a[j])
		v, ok2 := btSubtract(d[j], c[j])
		if !ok1 || !ok2 || u != v {
			return false
		}
	}
	return true
}

// A second difference is also carried forward by the linear part. Four
// observations suffice to prove constant acceleration on this trajectory.
func btQuadratic(out []int64, path *[8][btFields]int64, periods int64) bool {
	if periods > 1<<32 {
		return false
	}
	for i := 0; i < 4; i++ {
		if !btFits(path[i][:len(out)], btMax/4) {
			return false
		}
	}
	// Split the even factor before multiplication. At 2^32 periods
	// the result is 2^63 - 2^31 and all smaller counts are safe.
	x, y := periods, periods-1
	if x%2 == 0 {
		x /= 2
	} else {
		y /= 2
	}
	pairs := x * y
	for j := range out {
		a, b, c, d := path[0][j], path[1][j], path[2][j], path[3][j]
		second := (c - b) - (b - a)
		if second != (d-c)-(c-b) {
			return false
		}
		value, ok := btAddProduct(a, periods, b-a)
		if !ok {
			return false
		}
		out[j], ok = btAddProduct(value, pairs, second)
		if !ok {
			return false
		}
	}
	return true
}

// If two displacements agree, every later displacement agrees at the
// same lag, since one period acts linearly on differences of states.
func btProbe(out, state []int64, schedule [][][]int64, periods int64) bool {
	var path [8][btFields]int64
	copy(path[0][:], state)
	d := len(state)
	for i := 1; i < len(path); i++ {
		prev, cur := path[i-1][:d], path[i][:d]
		copy(cur, prev)
		if !btLiteral(cur, schedule, int64(len(schedule))) {
			return false
		}
		if int64(i) == periods || path[i] == path[i-1] {
			copy(out, cur)
			return true
		}
		if path[i] == path[0] {
			copy(out, path[periods%int64(i)][:d])
			return true
		}
		for start := i - 2; start >= 0; start-- {
			if !btSameChange(prev, cur, path[start][:d], path[start+1][:d]) {
				continue
			}
			lag := int64(i - 1 - start)
			remaining := periods - int64(start)
			blocks := remaining / lag
			partial := int64(start) + remaining%lag
			for j, v := range prev {
				shift, ok := btSubtract(v, path[start][j])
				if !ok {
					return false
				}
				out[j], ok = btAddProduct(path[partial][j], blocks, shift)
				if !ok {
					return false
				}
			}
			return true
		}
		if i == 3 && periods > 7 && btQuadratic(out, &path, periods) {
			return true
		}
	}
	return false
}

func btPower(x []int64, schedule [][][]int64, periods int64) bool {
	d := len(x)
	var storage [2][btFields][btFields + 1]int64
	var rows [2][btFields][]int64
	for i := 0; i < d; i++ {
		rows[0][i] = storage[0][i][:d+1]
		rows[1][i] = storage[1][i][:d+1]
	}
	power, limit := schedule[0], btRawLimit
	slot := 0
	for _, step := range schedule[1:] {
		next := rows[slot][:d]
		if !btCompose(next, step, power, limit) {
			return false
		}
		power, limit = next, btLimit(next)
		slot = 1 - slot
	}

	var work [btFields]int64
	src, dst := x, work[:d]
	for periods > 0 {
		if periods&1 != 0 {
			if !btApply(dst, src, power, limit) {
				return false
			}
			src, dst = dst, src
		}
		periods >>= 1
		if periods == 0 {
			break
		}
		next := rows[slot][:d]
		if !btCompose(next, power, power, limit) {
			return false
		}
		power, limit = next, btLimit(next)
		slot = 1 - slot
	}
	copy(x, src)
	return true
}

// Try returns an exact state, or nil and false when the machine arithmetic
// cannot be certified. The caller owns the returned slice.
func Try(state []int64, schedule [][][]int64, ticks int64) ([]int64, bool) {
	p := int64(len(schedule))
	periods, rest := ticks/p, ticks%p
	out := make([]int64, len(state))
	if ticks <= 8 || periods <= 2 {
		copy(out, state)
		if !btLiteral(out, schedule, ticks) {
			return nil, false
		}
		return out, true
	}
	if !btProbe(out, state, schedule, periods) {
		copy(out, state)
		if !btPower(out, schedule, periods) {
			// A matrix can outgrow the actual orbit. Retry only short jobs.
			if ticks > 512 {
				return nil, false
			}
			copy(out, state)
			if !btLiteral(out, schedule, ticks) {
				return nil, false
			}
			return out, true
		}
	}
	if rest != 0 && !btLiteral(out, schedule, rest) {
		return nil, false
	}
	return out, true
}
