// Package parser reads bounded deterministic workflow requests.
package parser

import "bytes"

const (
	maxInput   = 16 << 20
	maxStates  = 200_000
	maxQueries = 200_000
	maxCost    = 1_000_000
	maxTicks   = 1_000_000_000_000_000
)

type cursor struct {
	src []byte
	pos int
}

func space(c byte) bool {
	return c == ' ' || c == '\n' || c == '\r' || c == '\t'
}

// take consumes one non-whitespace byte. Neither a raw NUL nor the end
// marker can satisfy any punctuation or digit check.
func (p *cursor) take() byte {
	for i := p.pos; i < len(p.src); i++ {
		c := p.src[i]
		if c > ' ' || !space(c) {
			p.pos = i + 1
			return c
		}
	}
	p.pos = len(p.src)
	return 0
}

// field consumes a number and the punctuation that follows it. Callers
// always require a specific delimiter. A zero delimiter signals failure.
func (p *cursor) field() (int64, byte) {
	c := p.take()
	negative := c == '-'
	if negative {
		if p.pos == len(p.src) {
			return 0, 0
		}
		c = p.src[p.pos] // no whitespace after the sign
		p.pos++
	}
	d := c - '0'
	if d > 9 {
		return 0, 0
	}
	// Both signs of zero end the number immediately. A second digit
	// would be returned as the delimiter and rejected.
	if d == 0 {
		return 0, p.take()
	}
	// After the first digit allow at most 15 more and a delimiter.
	// Even 17 consecutive digits fit int64. That case exhausts the
	// window and fails before any result is returned.
	v := int64(d)
	tail := p.src[p.pos:]
	for i, b := range tail[:min(len(tail), 16)] {
		if digit := b - '0'; digit <= 9 {
			v = 10*v + int64(digit)
			continue
		}
		if negative {
			v = -v
		}
		p.pos += i
		if b > ' ' {
			p.pos++
			return v, b
		}
		return v, p.take()
	}
	return 0, 0
}

func separatedBy(c byte, last bool) bool {
	if last {
		return c == ']'
	}
	return c == ','
}

// Parse up to eight states before doing any sizing pass. Larger arrays
// need one count of the remaining commas. The count only sizes storage.
// Every entry and separator is still validated, including the final one.
func (p *cursor) successors() []int {
	var first [8]int
	highest := 0
	for i := range first {
		v, delim := p.field()
		if v < 0 || v >= maxStates {
			return nil
		}
		first[i] = int(v)
		highest = max(highest, int(v))
		if delim == ']' {
			if highest > i {
				return nil
			}
			return append([]int(nil), first[:i+1]...)
		}
		if delim != ',' {
			return nil
		}
	}

	tail := p.src[p.pos:]
	end := bytes.IndexByte(tail, ']')
	if end < 1 {
		return nil
	}
	remaining := 1 + bytes.Count(tail[:end], []byte{','})
	n := len(first) + remaining
	// At least one digit per remaining state and per cost, plus punctuation.
	if n > maxStates || highest >= n || end < 2*remaining-1 || len(tail)-end < 2*n+7 {
		return nil
	}
	next := make([]int, n)
	copy(next, first[:])
	for i := len(first); i < n; i++ {
		v, delim := p.field()
		if v < 0 || v >= int64(n) || !separatedBy(delim, i == n-1) {
			return nil
		}
		next[i] = int(v)
	}
	return next
}

func (p *cursor) pair(dst *[2]int64, n int64) byte {
	if p.take() != '[' {
		return 0
	}
	start, comma := p.field()
	if comma != ',' || start < 0 || start >= n {
		return 0
	}
	ticks, end := p.field()
	if end != ']' || ticks < 0 || ticks > maxTicks {
		return 0
	}
	*dst = [2]int64{start, ticks}
	return p.take()
}

func (p *cursor) requests(n int64) [][2]int64 {
	switch p.take() {
	case ']':
		return [][2]int64{}
	case '[':
		p.pos--
	default:
		return nil
	}
	var first [4][2]int64
	for i := range first {
		switch p.pair(&first[i], n) {
		case ']':
			return append([][2]int64(nil), first[:i+1]...)
		case ',':
			continue
		default:
			return nil
		}
	}
	tail := p.src[p.pos:]
	remaining := bytes.Count(tail, []byte{'['})
	count := len(first) + remaining
	// Each remaining pair needs at least five bytes, plus separators
	// and the two enclosing brackets at the end.
	if remaining == 0 || count > maxQueries || len(tail) < 6*remaining+1 {
		return nil
	}
	pairs := make([][2]int64, count)
	copy(pairs, first[:])
	for i := len(first); i < count; i++ {
		if !separatedBy(p.pair(&pairs[i], n), i == count-1) {
			return nil
		}
	}
	return pairs
}

// Read accepts exactly [successors, costs, queries]. It never modifies
// the input. On failure no partial answer escapes.
func Read(data []byte) ([]int, []int64, [][2]int64, bool) {
	p := cursor{src: data}
	if len(data) < 12 || len(data) > maxInput || p.take() != '[' || p.take() != '[' {
		return nil, nil, nil, false
	}
	next := p.successors()
	if next == nil || p.take() != ',' || p.take() != '[' {
		return nil, nil, nil, false
	}
	costs := make([]int64, len(next))
	for i := range costs {
		v, delim := p.field()
		if v < -maxCost || v > maxCost || !separatedBy(delim, i == len(next)-1) {
			return nil, nil, nil, false
		}
		costs[i] = v
	}
	if p.take() != ',' || p.take() != '[' {
		return nil, nil, nil, false
	}
	queries := p.requests(int64(len(next)))
	if queries == nil || p.take() != ']' {
		return nil, nil, nil, false
	}
	for _, c := range data[p.pos:] {
		if !space(c) {
			return nil, nil, nil, false
		}
	}
	return next, costs, queries, true
}
