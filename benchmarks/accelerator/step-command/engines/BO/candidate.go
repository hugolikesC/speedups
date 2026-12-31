// Package engine applies a bounded schedule of simultaneous affine updates.
package engine

import "slices"

const (
	fieldLimit       = 16
	upper      int64 = 1<<63 - 1
	lower      int64 = -1 << 63
)

func addExact(a, b int64) (int64, bool) {
	if (b > 0 && a > upper-b) || (b < 0 && a < lower-b) {
		return 0, false
	}
	return a + b, true
}

func subExact(a, b int64) (int64, bool) {
	if (b > 0 && a < lower+b) || (b < 0 && a > upper+b) {
		return 0, false
	}
	return a - b, true
}

// addProduct proves the product fits before forming it. A factor of -1
// can be handled by subtraction even when negation alone would overflow.
func addProduct(acc, a, b int64) (int64, bool) {
	switch {
	case a == 0 || b == 0:
		return acc, true
	case a == 1:
		return addExact(acc, b)
	case a == -1:
		return subExact(acc, b)
	case b == 1:
		return addExact(acc, a)
	case b == -1:
		return subExact(acc, a)
	}
	const small = 1 << 30
	if a < -small || a > small || b < -small || b > small {
		switch {
		case a > 0:
			if b < lower/a || b > upper/a {
				return 0, false
			}
		case b > 0:
			if a < lower/b {
				return 0, false
			}
		default:
			if a < upper/b {
				return 0, false
			}
		}
	}
	return addExact(acc, a*b)
}

// Splitting the count permits a small starting value to cancel the excess
// of a total displacement just outside the signed range.
func displace(base, delta, count int64) (int64, bool) {
	if delta == 0 || count == 0 {
		return base, true
	}
	half := count / 2
	v, ok := addProduct(base, delta, half)
	if !ok {
		return 0, false
	}
	return addProduct(v, delta, count-half)
}

// A link represents offset + sign * input[source], including constant rows.
type link struct {
	source       int
	sign, offset int64
}

func (a link) after(b link) link {
	return link{b.source, a.sign * b.sign, a.offset + a.sign*b.offset}
}

type links [fieldLimit]link

// Record both the full schedule and the initial steps needed at the end.
// Every raw link has a sign in {-1,0,1} and adds at most 1,000,000 in
// magnitude. Composing up to 16 steps gives offsets at most 16,000,000.
func makeLinks(schedule [][][]int64, tail int, period, prefix *links) bool {
	var scratch links
	cur, next := period, &scratch
	n := len(schedule[0])
	for i := range n {
		cur[i] = link{i, 1, 0}
	}
	for t, step := range schedule {
		if t == tail {
			copy(prefix[:n], cur[:n])
		}
		for i, row := range step {
			a := link{offset: row[n]}
			for j, c := range row[:n] {
				if c == 0 {
					continue
				}
				if a.sign != 0 || (c != 1 && c != -1) {
					return false
				}
				a.source, a.sign = j, c
			}
			next[i] = a.after(cur[a.source])
		}
		cur, next = next, cur
	}
	if cur != period {
		copy(period[:n], cur[:n])
	}
	return true
}

// Trace each output backwards from the residual prefix. At most 16 links
// precede the first revisit and fewer than 16 more finish a partial cycle.
// All unscaled offsets, differences and initial terms stay below 10^9.
func follow(state, result []int64, period, prefix *links, count int64) bool {
	type visit struct {
		tag                int
		left, sign, offset int64
	}
	var seen [fieldLimit]visit
	for i := range result {
		path := prefix[i]
		left := count
		var copies, drift int64
		for left > 0 && path.sign != 0 {
			old := &seen[path.source]
			if old.tag == i+1 {
				span := old.left - left
				copies = left / span
				if old.sign == path.sign {
					drift = path.offset - old.offset
				} else if copies%2 != 0 {
					// Two traversals of a sign-reversing cycle cancel.
					path.sign, path.offset = old.sign, old.offset
				}
				for r := left % span; r > 0; r-- {
					path = path.after(period[path.source])
				}
				break
			}
			*old = visit{i + 1, left, path.sign, path.offset}
			path = path.after(period[path.source])
			left--
		}
		base := path.offset + path.sign*state[path.source]
		v, ok := displace(base, drift, copies)
		if !ok {
			return false
		}
		result[i] = v
	}
	return true
}

// With both operands bounded by 2^29, an offset and any partial sum of
// at most 16 products have magnitude at most 2^29 + 2^62. Every raw
// schedule entry already satisfies this bound on operands.
func smallEntries(values []int64) bool {
	for _, v := range values {
		if v < -(1<<29) || v > 1<<29 {
			return false
		}
	}
	return true
}

func applyRow(row, state []int64, small bool) (int64, bool) {
	total := row[len(state)]
	if small {
		for j, v := range state {
			total += row[j] * v
		}
		return total, true
	}
	for j, c := range row[:len(state)] {
		if c != 0 {
			v, ok := addProduct(total, c, state[j])
			if !ok {
				return 0, false
			}
			total = v
		}
	}
	return total, true
}

// Calls are limited to a short initial run or a bounded remainder.
func literal(state []int64, schedule [][][]int64, steps int64) bool {
	var next [fieldLimit]int64
	t := 0
	for ; steps > 0; steps-- {
		small := smallEntries(state)
		for i, row := range schedule[t] {
			v, ok := applyRow(row, state, small)
			if !ok {
				return false
			}
			next[i] = v
		}
		copy(state, next[:len(state)])
		t++
		if t == len(schedule) {
			t = 0
		}
	}
	return true
}

// If F(x+h) = F(x)+h for the period map F, its linear part fixes h.
// Test h = F^k(x)-x for four small k. Then F^(mk)(x) = x + m*h.
func shortDrift(x, result []int64, schedule [][][]int64, count int64) bool {
	var prev, first [fieldLimit]int64
	p := int64(len(schedule))
	copy(result, x)
	if !literal(result, schedule, p) {
		return false
	}
	if slices.Equal(result, x) {
		return true
	}
	for i := range x {
		change, ok := subExact(result[i], x[i])
		if !ok {
			return false
		}
		first[i] = change
	}
	for k := int64(1); k <= 4; k++ {
		copy(prev[:], result)
		if !literal(result, schedule, p) {
			return false
		}
		if slices.Equal(result, prev[:len(x)]) {
			return true
		}
		match := true
		for i, v := range result {
			expect, ok := addExact(prev[i], first[i])
			if !ok || v != expect {
				match = false
				break
			}
		}
		if match {
			for i, origin := range x {
				h, ok := subExact(prev[i], origin)
				if !ok {
					return false
				}
				value, ok := displace(origin, h, count/k)
				if !ok {
					return false
				}
				result[i] = value
			}
			return literal(result, schedule, (count%k)*p)
		}
	}
	return false
}

type affineBlock [fieldLimit][fieldLimit + 1]int64

func (m *affineBlock) small(n int) bool {
	for i := range n {
		if !smallEntries(m[i][:n+1]) {
			return false
		}
	}
	return true
}

// Write one row of outer after inner into separate storage.
func composeRow(dst, outer []int64, inner *affineBlock, n int, small bool) bool {
	clear(dst[:n])
	dst[n] = outer[n]
	for j, c := range outer[:n] {
		if c == 0 {
			continue
		}
		if small {
			for k, a := range inner[j][:n+1] {
				dst[k] += c * a
			}
			continue
		}
		for k, a := range inner[j][:n+1] {
			if a != 0 {
				v, ok := addProduct(dst[k], c, a)
				if !ok {
					return false
				}
				dst[k] = v
			}
		}
	}
	return true
}

func powerPeriods(state []int64, schedule [][][]int64, count int64) bool {
	var a, b affineBlock
	cur, next := &a, &b
	n := len(state)
	for i, row := range schedule[0] {
		copy(cur[i][:], row)
	}
	for _, step := range schedule[1:] {
		small := cur.small(n)
		for i, row := range step {
			if !composeRow(next[i][:], row, cur, n, small) {
				return false
			}
		}
		cur, next = next, cur
	}
	for {
		small := cur.small(n)
		if count&1 != 0 {
			var values [fieldLimit]int64
			tiny := small && smallEntries(state)
			for i := range n {
				v, ok := applyRow(cur[i][:], state, tiny)
				if !ok {
					return false
				}
				values[i] = v
			}
			copy(state, values[:n])
		}
		count >>= 1
		if count == 0 {
			return true
		}
		for i := range n {
			if !composeRow(next[i][:], cur[i][:], cur, n, small) {
				return false
			}
		}
		cur, next = next, cur
	}
}

// Try returns an independent exact answer, or nil and false for a wider solver.
func Try(state []int64, schedule [][][]int64, ticks int64) ([]int64, bool) {
	result := make([]int64, len(state))
	length := int64(len(schedule))
	count, tail := ticks/length, ticks%length
	if ticks > 8 && count >= 2 {
		var period, prefix links
		if makeLinks(schedule, int(tail), &period, &prefix) {
			if !follow(state, result, &period, &prefix, count) {
				return nil, false
			}
			return result, true
		}
	}
	if ticks <= 64 || count <= int64(len(state)) {
		copy(result, state)
		if !literal(result, schedule, ticks) {
			return nil, false
		}
		return result, true
	}
	if count < 5 || !shortDrift(state, result, schedule, count) {
		copy(result, state)
		if !powerPeriods(result, schedule, count) {
			// A large matrix can still act on a small bounded trajectory.
			if ticks > 256 {
				return nil, false
			}
			copy(result, state)
			tail = ticks
		}
	}
	if !literal(result, schedule, tail) {
		return nil, false
	}
	return result, true
}
