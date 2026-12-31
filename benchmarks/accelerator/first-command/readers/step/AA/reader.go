// Package parser reads a bounded state, matrix schedule and tick count.
package parser

import "bytes"

const (
	maxInput = 128 << 10
	maxSide  = 16
	maxEntry = 1_000_000
	maxTicks = 1_000_000_000_000_000
)

type cursor struct {
	data []byte
	pos  int
}

// next consumes one non-whitespace byte. EOF is distinct from every
// possible byte, including a literal NUL after the closing bracket.
func (p *cursor) next() int {
	for p.pos < len(p.data) {
		c := p.data[p.pos]
		p.pos++
		switch c {
		case ' ', '\t', '\n', '\r':
			continue
		}
		return int(c)
	}
	return -1
}

// field consumes an integer and its separator. Every caller requires
// either a comma or a closing bracket, so a digit after zero must fail.
func (p *cursor) field(limit int64) (int64, int) {
	c := p.next()
	negative := c == '-'
	if negative {
		if p.pos == len(p.data) {
			return 0, -1
		}
		c = int(p.data[p.pos])
		p.pos++
	}
	if c < '0' || c > '9' {
		return 0, -1
	}
	value := int64(c - '0')
	if value != 0 {
		i := p.pos
		for i < len(p.data) {
			digit := p.data[i] - '0'
			if digit > 9 {
				break
			}
			// The previous magnitude is at most 10^15, so this
			// multiplication stays exact even for a rejected digit.
			value = value*10 + int64(digit)
			if value > limit {
				return 0, -1
			}
			i++
		}
		p.pos = i
		if negative {
			value = -value
		}
	}
	return value, p.next()
}

// The schedule opener has already been read. Each matrix requires
// d+1 open brackets and at least 2*(d+1)^2-1 bytes. With separators,
// the schedule closer and the shortest tick suffix, m matrices require
// at least 2*m*(d+1)^2+3 bytes here. The state machine checks the shape.
func matrixCount(rest []byte, d int) int {
	width := d + 1
	unit := 2 * width * width
	if len(rest) < unit+3 {
		return 0
	}
	if len(rest) < 2*unit+3 {
		return 1
	}
	opens := bytes.Count(rest, []byte{'['})
	count := opens / width
	if count < 1 || count > maxSide || count*width != opens || len(rest) < count*unit+3 {
		return 0
	}
	return count
}

// schedule loops over structural tokens. The hot row state reads all
// d coefficients followed by the constant term before transitioning.
func (p *cursor) schedule(d int, values []int64, matrices [][][]int64) bool {
	const (
		openMatrix = iota
		openRow
		afterRow
		afterMatrix
	)
	rows := make([][]int64, d*len(matrices))
	phase := openMatrix
	matrix, row, rowLimit := 0, 0, 0
	for {
		token := p.next()
		switch phase {
		case openMatrix:
			if token != '[' {
				return false
			}
			rowLimit = row + d
			matrices[matrix] = rows[row:rowLimit:rowLimit]
			matrix++
			phase = openRow
		case openRow:
			if token != '[' {
				return false
			}
			line := values[: d+1 : d+1]
			for j := 0; j < d; j++ {
				v, sep := p.field(maxEntry)
				if sep != ',' {
					return false
				}
				line[j] = v
			}
			v, sep := p.field(maxEntry)
			if sep != ']' {
				return false
			}
			line[d] = v
			rows[row] = line
			row++
			values = values[d+1:]
			phase = afterRow
		case afterRow:
			if row == rowLimit {
				if token != ']' {
					return false
				}
				phase = afterMatrix
			} else {
				if token != ',' {
					return false
				}
				phase = openRow
			}
		case afterMatrix:
			if matrix == len(matrices) {
				return token == ']'
			}
			if token != ',' {
				return false
			}
			phase = openMatrix
		}
	}
}

// Read accepts exactly one [state,schedule,ticks] document. A failure
// never exposes partial values and the input remains read-only.
func Read(data []byte) ([]int64, [][][]int64, int64, bool) {
	if len(data) < len("[[0],[[[0,0]]],0]") || len(data) > maxInput {
		return nil, nil, 0, false
	}
	p := cursor{data: data}
	if p.next() != '[' || p.next() != '[' {
		return nil, nil, 0, false
	}
	var initial [maxSide]int64
	d := 0
	for {
		if d == len(initial) {
			return nil, nil, 0, false
		}
		v, sep := p.field(maxEntry)
		initial[d] = v
		d++
		if sep == ']' {
			break
		}
		if sep != ',' {
			return nil, nil, 0, false
		}
	}
	if p.next() != ',' || p.next() != '[' {
		return nil, nil, 0, false
	}
	count := matrixCount(data[p.pos:], d)
	if count == 0 {
		return nil, nil, 0, false
	}
	values := make([]int64, d+count*d*(d+1))
	copy(values, initial[:d])
	matrices := make([][][]int64, count)
	if !p.schedule(d, values[d:], matrices) || p.next() != ',' {
		return nil, nil, 0, false
	}
	ticks, end := p.field(maxTicks)
	if end != ']' || ticks < 0 || p.next() != -1 {
		return nil, nil, 0, false
	}
	return values[:d:d], matrices, ticks, true
}
