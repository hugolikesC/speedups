// Package parser reads bounded integer states and affine schedules.
package parser

import "bytes"

const (
	maxInput     = 128 << 10
	maxDimension = 16
	maxPeriod    = 16
	entryLimit   = 1_000_000
	tickLimit    = 1_000_000_000_000_000
)

type cursor struct {
	src []byte
	pos int
}

func space(b byte) bool {
	return b == ' ' || b == '\n' || b == '\r' || b == '\t'
}

// Only punctuation and digits can succeed at a call site. Zero signals
// an exhausted cursor and also rejects embedded NUL bytes.
func (p *cursor) take() byte {
	for i := p.pos; i < len(p.src); i++ {
		b := p.src[i]
		if b > ' ' || !space(b) {
			p.pos = i + 1
			return b
		}
	}
	p.pos = len(p.src)
	return 0
}

// number consumes a signed integer and the next non-space byte. Each
// caller requires the exact separator, so a zero separator means failure.
func (p *cursor) number(limit int64) (int64, byte) {
	first := p.take()
	neg := first == '-'
	if neg {
		if p.pos == len(p.src) {
			return 0, 0
		}
		first = p.src[p.pos] // no whitespace between minus and digit
		p.pos++
	}
	d := first - '0'
	if d > 9 {
		return 0, 0
	}
	if d == 0 {
		// Both signs of zero terminate here. Any further digit would
		// occupy the separator position and fail the caller's check.
		return 0, p.take()
	}
	v := int64(d)
	for i := p.pos; i < len(p.src); i++ {
		c := p.src[i]
		digit := c - '0'
		if digit > 9 {
			if neg {
				v = -v
			}
			if c > ' ' {
				p.pos = i + 1
				return v, c
			}
			p.pos = i
			return v, p.take()
		}
		// Before this update v <= limit <= 10^15, so 10*v+9 fits int64.
		v = 10*v + int64(digit)
		if v > limit {
			return 0, 0
		}
	}
	return 0, 0
}

func separator(last bool) byte {
	if last {
		return ']'
	}
	return ','
}

// A compact single digit followed by the required separator is common
// in matrices. Other entries use the same parser as the initial state.
func (p *cursor) row(out []int64) bool {
	if p.take() != '[' {
		return false
	}
	for j := range out {
		want := separator(j == len(out)-1)
		i := p.pos
		if i+1 < len(p.src) && p.src[i+1] == want {
			digit := p.src[i] - '0'
			if digit > 9 {
				return false
			}
			out[j] = int64(digit)
			p.pos = i + 2
			continue
		}
		value, delim := p.number(entryLimit)
		if delim != want {
			return false
		}
		out[j] = value
	}
	return true
}

// After the schedule opener each matrix contributes d+1 opening
// brackets. Even with one-byte entries it needs 2*(d+1)^2 bytes
// including its separator. The shortest final suffix is ",0]".
func period(tail []byte, width int) int {
	budget := len(tail) - 3
	minimum := 2 * width * width
	if budget < minimum {
		return 0
	}
	if budget < 2*minimum {
		return 1 // only one matrix can fit, still validate every token
	}
	openings := bytes.Count(tail, []byte{'['})
	if openings < width || openings > maxPeriod*width || openings%width != 0 {
		return 0
	}
	m := openings / width
	if m*minimum > budget {
		return 0
	}
	return m
}

// At most two rows imply d <= 2, period <= 2 and at most eight words.
// The tiny form keeps the two levels of slice descriptors in the same
// allocation as the values. Larger forms need one slice per level.
type tinyBlock struct {
	schedule [2][][]int64
	rows     [2][]int64
	values   [8]int64
}

func storage(d, m int) ([]int64, [][]int64, [][][]int64) {
	rows := d * m
	size := d + rows*(d+1)
	if rows <= 2 {
		b := new(tinyBlock)
		return b.values[:size:size], b.rows[:rows:rows], b.schedule[:m:m]
	}
	return make([]int64, size), make([][]int64, rows), make([][][]int64, m)
}

// Read returns the initial state, matrices and tick count. It shares no
// storage with data. Each returned slice has capacity equal to its length.
func Read(data []byte) ([]int64, [][][]int64, int64, bool) {
	p := cursor{src: data}
	if len(data) < 17 || len(data) > maxInput || p.take() != '[' || p.take() != '[' {
		return nil, nil, 0, false
	}
	var initial [maxDimension]int64
	d := 0
	for {
		v, delim := p.number(entryLimit)
		initial[d] = v
		d++
		if delim == ']' {
			break
		}
		if delim != ',' || d == maxDimension {
			return nil, nil, 0, false
		}
	}
	if p.take() != ',' || p.take() != '[' {
		return nil, nil, 0, false
	}
	width := d + 1
	m := period(data[p.pos:], width)
	if m == 0 {
		return nil, nil, 0, false
	}

	values, rows, schedule := storage(d, m)
	state := values[:d:d]
	copy(state, initial[:d])
	values = values[d:]
	for i := range schedule {
		if p.take() != '[' {
			return nil, nil, 0, false
		}
		matrix := rows[:d:d]
		rows = rows[d:]
		schedule[i] = matrix
		for j := range matrix {
			row := values[:width:width]
			values = values[width:]
			if !p.row(row) || p.take() != separator(j == d-1) {
				return nil, nil, 0, false
			}
			matrix[j] = row
		}
		if p.take() != separator(i == m-1) {
			return nil, nil, 0, false
		}
	}
	if p.take() != ',' {
		return nil, nil, 0, false
	}
	ticks, end := p.number(tickLimit)
	if end != ']' || ticks < 0 {
		return nil, nil, 0, false
	}
	for _, b := range data[p.pos:] {
		if !space(b) {
			return nil, nil, 0, false
		}
	}
	return state, schedule, ticks, true
}
