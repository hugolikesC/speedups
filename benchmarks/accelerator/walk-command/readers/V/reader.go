// Package parser reads the three integer arrays of a workflow request.
package parser

import "bytes"

const (
	maxInput        = 16 << 20
	maxRows         = 200000
	maxTicks  int64 = 1_000_000_000_000_000
	badNumber       = maxTicks + 1
)

type cursor struct {
	tail []byte
}

func trim(b []byte) []byte {
	for len(b) > 0 {
		switch b[0] {
		case ' ', '\t', '\r', '\n':
			b = b[1:]
		default:
			return b
		}
	}
	return b
}

func (p *cursor) take(c byte) bool {
	b := p.tail
	if len(b) > 0 && b[0] == c {
		p.tail = b[1:]
		return true
	}
	return p.spaced(c)
}

func (p *cursor) spaced(c byte) bool {
	b := trim(p.tail)
	if len(b) == 0 || b[0] != c {
		return false
	}
	p.tail = b[1:]
	return true
}

// number consumes at most 16 digits, so even the largest intermediate
// fits in int64. A zero consumes exactly one digit. In either case any
// unconsumed digit fails the mandatory comma or closing bracket check.
func (p *cursor) number() int64 {
	b := p.tail
	if len(b) > 0 && b[0] <= ' ' {
		b = trim(b)
	}
	if len(b) == 0 {
		return badNumber
	}
	negative := b[0] == '-'
	if negative {
		b = b[1:]
		if len(b) == 0 {
			return badNumber
		}
	}
	first := b[0] - '0'
	if first > 9 {
		return badNumber
	}
	if first == 0 {
		p.tail = b[1:]
		return 0
	}

	digits := b[:min(16, len(b))]
	v := int64(first)
	i := 1
	for i+1 < len(digits) {
		a, d := digits[i]-'0', digits[i+1]-'0'
		if a > 9 || d > 9 {
			break
		}
		v = v*100 + int64(10*a+d)
		i += 2
	}
	if i < len(digits) {
		if d := digits[i] - '0'; d <= 9 {
			v = v*10 + int64(d)
			i++
		}
	}
	p.tail = b[i:]
	if negative {
		return -v
	}
	return v
}

// Read leaves data untouched. Counts size the arrays but never substitute
// for validating the tokens and delimiters.
func Read(data []byte) ([]int, []int64, [][2]int64, bool) {
	if len(data) < 12 || len(data) > maxInput {
		return nil, nil, nil, false
	}
	p := cursor{tail: data}
	if !p.take('[') || !p.take('[') {
		return nil, nil, nil, false
	}
	stop := bytes.IndexByte(p.tail, ']')
	if stop < 1 {
		return nil, nil, nil, false
	}
	n := 1
	if stop >= 3 {
		n += bytes.Count(p.tail[:stop], []byte{','})
	}
	// Each nonempty scalar array needs at least 2*n-1 interior bytes.
	// At stop the remaining input begins with "],[" and ends with "],[]]".
	if n > maxRows || stop < 2*n-1 || len(p.tail)-stop < 2*n+7 {
		return nil, nil, nil, false
	}

	next := make([]int, n)
	for i := range next {
		if i != 0 && !p.take(',') {
			return nil, nil, nil, false
		}
		x := p.number()
		if x < 0 || x >= int64(n) {
			return nil, nil, nil, false
		}
		next[i] = int(x)
	}
	if !p.take(']') || !p.take(',') || !p.take('[') || len(p.tail) < 2*n+4 {
		return nil, nil, nil, false
	}
	cost := make([]int64, n)
	for i := range cost {
		if i != 0 && !p.take(',') {
			return nil, nil, nil, false
		}
		v := p.number()
		if v < -1_000_000 || v > 1_000_000 {
			return nil, nil, nil, false
		}
		cost[i] = v
	}
	if !p.take(']') || !p.take(',') || !p.take('[') {
		return nil, nil, nil, false
	}

	p.tail = trim(p.tail)
	if len(p.tail) < 2 {
		return nil, nil, nil, false
	}
	m := 0
	if p.tail[0] == '[' {
		m = bytes.Count(p.tail, []byte{'['})
		// Five bytes per pair, m-1 commas and two closing brackets.
		if m > maxRows || len(p.tail) < 6*m+1 {
			return nil, nil, nil, false
		}
	} else if p.tail[0] != ']' {
		return nil, nil, nil, false
	}
	queries := make([][2]int64, m)
	for i := range queries {
		if (i != 0 && !p.take(',')) || !p.take('[') {
			return nil, nil, nil, false
		}
		x := p.number()
		if x < 0 || x >= int64(n) || !p.take(',') {
			return nil, nil, nil, false
		}
		ticks := p.number()
		if ticks < 0 || ticks > maxTicks || !p.take(']') {
			return nil, nil, nil, false
		}
		queries[i] = [2]int64{x, ticks}
	}
	if !p.take(']') || !p.take(']') || len(trim(p.tail)) != 0 {
		return nil, nil, nil, false
	}
	return next, cost, queries, true
}
