// Package parser reads the three-array integer workflow format.
package parser

import "bytes"

const (
	maxItems            = 200_000
	maxTicks            = 1_000_000_000_000_000
	invalidNumber int64 = 1 << 60 // outside every permitted field range
)

type reader struct {
	data []byte
	pos  int
}

func spaces(data []byte, i int) int {
	for i < len(data) {
		switch data[i] {
		case ' ', '\t', '\n', '\r':
			i++
		default:
			return i
		}
	}
	return i
}

func (r *reader) take(want byte) bool {
	i := r.pos
	if i < len(r.data) && r.data[i] <= ' ' {
		i = spaces(r.data, i)
		r.pos = i
	}
	if i >= len(r.data) || r.data[i] != want {
		return false
	}
	r.pos = i + 1
	return true
}

// number consumes the required delimiter as well. At most sixteen digits
// enter the accumulator, or just one for a leading zero. An extra digit
// therefore fails the delimiter check without any arithmetic overflow.
func (r *reader) number(delimiter byte) int64 {
	b, i := r.data, r.pos
	if i < len(b) && b[i] <= ' ' {
		i = spaces(b, i)
	}
	if i >= len(b) {
		return invalidNumber
	}
	neg := b[i] == '-'
	if neg {
		i++
		if i == len(b) {
			return invalidNumber
		}
	}
	d := b[i] - '0'
	if d > 9 {
		return invalidNumber
	}
	v := int64(d)
	i++
	if d != 0 {
		stop := min(i+15, len(b))
		for i < stop {
			d = b[i] - '0'
			if d > 9 {
				break
			}
			v = v*10 + int64(d)
			i++
		}
	}
	// Compact inputs finish the field with a single byte comparison.
	if i < len(b) && b[i] == delimiter {
		r.pos = i + 1
	} else {
		r.pos = i
		if !r.take(delimiter) {
			return invalidNumber
		}
	}
	if neg {
		return -v
	}
	return v
}

func delimiter(i, n int) byte {
	if i+1 == n {
		return ']'
	}
	return ','
}

// Only flat integers are valid here. Count punctuation to size the output,
// then check the exact syntax and successor bounds in the decoding pass.
func (r *reader) successors() []int {
	b := r.data[r.pos:]
	end := bytes.IndexByte(b, ']')
	if end < 1 {
		return nil
	}
	n := 1
	if end > 1 {
		n += bytes.Count(b[:end], []byte{','})
	}
	// Even single-digit entries need n digits and n-1 commas. Allow
	// enough space for the cost array and the shortest possible suffix.
	if n > maxItems || end < 2*n-1 || len(b)-end < 2*n+7 {
		return nil
	}
	result := make([]int, n)
	for i := range result {
		v := r.number(delimiter(i, n))
		if v < 0 || v >= int64(n) {
			return nil
		}
		result[i] = int(v)
	}
	return result
}

func (r *reader) pair(n int) ([2]int64, bool) {
	if !r.take('[') {
		return [2]int64{}, false
	}
	start := r.number(',')
	if start < 0 || start >= int64(n) {
		return [2]int64{}, false
	}
	ticks := r.number(']')
	if ticks < 0 || ticks > maxTicks {
		return [2]int64{}, false
	}
	return [2]int64{start, ticks}, true
}

func (r *reader) queries(n int) [][2]int64 {
	if r.take(']') {
		return [][2]int64{}
	}
	first, ok := r.pair(n)
	if !ok {
		return nil
	}
	if r.take(']') {
		return [][2]int64{first}
	}
	if !r.take(',') {
		return nil
	}

	// There is exactly one opening bracket per remaining pair. A valid
	// suffix also has room for separators and both closing brackets.
	b := r.data[r.pos:]
	remaining := bytes.Count(b, []byte{'['})
	if remaining == 0 || remaining >= maxItems || len(b) < 6*remaining+1 {
		return nil
	}
	result := make([][2]int64, remaining+1)
	result[0] = first
	for i := 1; i < len(result); i++ {
		q, ok := r.pair(n)
		if !ok || !r.take(delimiter(i, len(result))) {
			return nil
		}
		result[i] = q
	}
	return result
}

// Read validates one complete workflow and returns independent result slices.
func Read(data []byte) ([]int, []int64, [][2]int64, bool) {
	if len(data) < 12 || len(data) > 16<<20 {
		return nil, nil, nil, false
	}
	r := reader{data: data}
	if !r.take('[') || !r.take('[') {
		return nil, nil, nil, false
	}
	next := r.successors()
	if next == nil || !r.take(',') || !r.take('[') {
		return nil, nil, nil, false
	}
	costs := make([]int64, len(next))
	for i := range costs {
		v := r.number(delimiter(i, len(costs)))
		if v < -1_000_000 || v > 1_000_000 {
			return nil, nil, nil, false
		}
		costs[i] = v
	}
	if !r.take(',') || !r.take('[') {
		return nil, nil, nil, false
	}
	queries := r.queries(len(next))
	if queries == nil || !r.take(']') || spaces(data, r.pos) != len(data) {
		return nil, nil, nil, false
	}
	return next, costs, queries, true
}
