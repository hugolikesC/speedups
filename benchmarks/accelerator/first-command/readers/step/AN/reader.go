// Package parser reads bounded integer state transitions in JSON arrays.
package parser

import "bytes"

const (
	maxEntry = 1_000_000
	maxTicks = 1_000_000_000_000_000
)

type cursor struct {
	data []byte
	pos  int
}

func skipSpace(b []byte, i int) int {
	for i < len(b) {
		switch b[i] {
		case ' ', '\n', '\r', '\t':
			i++
		default:
			return i
		}
	}
	return i
}

// NUL cannot start any accepted token, so it also marks end of input.
func (p *cursor) next() byte {
	i := skipSpace(p.data, p.pos)
	if i == len(p.data) {
		return 0
	}
	p.pos = i + 1
	return p.data[i]
}

// Every number ends with a comma or closing bracket. The caller checks
// that byte against the shape, so a second digit after zero is rejected.
func (p *cursor) field(limit int64) (int64, byte) {
	c := p.next()
	negative := c == '-'
	if negative {
		if p.pos == len(p.data) {
			return 0, 0
		}
		c = p.data[p.pos]
		p.pos++
	}
	if c < '0' || c > '9' {
		return 0, 0
	}
	v := int64(c - '0')
	if v != 0 {
		i := p.pos
		for i < len(p.data) {
			d := p.data[i] - '0'
			if d > 9 {
				break
			}
			// The previous value is at most 10^15, so this fits int64.
			v = 10*v + int64(d)
			if v > limit {
				return 0, 0
			}
			i++
		}
		p.pos = i
	}
	if negative {
		v = -v
	}
	return v, p.next()
}

// The two smallest single-matrix shapes fit in one exactly sized object.
// In larger shapes the three backing arrays grow only with output size.
func storage(d, count int) ([]int64, [][]int64, [][][]int64) {
	if count == 1 {
		switch d {
		case 1:
			var block struct {
				values   [3]int64
				rows     [1][]int64
				matrices [1][][]int64
			}
			return block.values[:], block.rows[:], block.matrices[:]
		case 2:
			var block struct {
				values   [8]int64
				rows     [2][]int64
				matrices [1][][]int64
			}
			return block.values[:], block.rows[:], block.matrices[:]
		}
	}
	return make([]int64, d+count*d*(d+1)), make([][]int64, count*d), make([][][]int64, count)
}

// Read returns the initial state, ordered matrices and tick count.
// Malformed or out-of-bounds input always returns nil, nil, 0, false.
func Read(data []byte) ([]int64, [][][]int64, int64, bool) {
	if len(data) > 128<<10 {
		return nil, nil, 0, false
	}
	p := cursor{data: data}
	if p.next() != '[' || p.next() != '[' {
		return nil, nil, 0, false
	}
	var initial [16]int64
	d := 0
	for {
		if d == len(initial) {
			return nil, nil, 0, false
		}
		x, sep := p.field(maxEntry)
		initial[d] = x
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

	// A minimal matrix plus its following comma or ']' occupies
	// 2*(d+1)^2 bytes. The final ",0]" requires three more.
	width := d + 1
	minBytes := 2 * width * width
	room := len(data) - p.pos - 3
	if room < minBytes {
		return nil, nil, 0, false
	}
	count := 1
	if room >= 2*minBytes {
		// Each matrix opens one array for itself and d for its rows.
		// A count is only a sizing hint. Check all syntax below.
		opens := bytes.Count(data[p.pos:], []byte{'['})
		if opens < width || opens > 16*width || opens%width != 0 {
			return nil, nil, 0, false
		}
		count = opens / width
		if room < count*minBytes {
			return nil, nil, 0, false
		}
	}
	values, rows, schedule := storage(d, count)
	state := values[:d:d]
	copy(state, initial[:d])
	values = values[d:]
	for k := range schedule {
		if k != 0 && p.next() != ',' {
			return nil, nil, 0, false
		}
		if p.next() != '[' {
			return nil, nil, 0, false
		}
		matrix := rows[:d:d]
		rows = rows[d:]
		schedule[k] = matrix
		for i := range matrix {
			if i != 0 && p.next() != ',' {
				return nil, nil, 0, false
			}
			if p.next() != '[' {
				return nil, nil, 0, false
			}
			row := values[:width:width]
			values = values[width:]
			matrix[i] = row
			for j := 0; j < d; j++ {
				x, sep := p.field(maxEntry)
				if sep != ',' {
					return nil, nil, 0, false
				}
				row[j] = x
			}
			x, sep := p.field(maxEntry)
			if sep != ']' {
				return nil, nil, 0, false
			}
			row[d] = x
		}
		if p.next() != ']' {
			return nil, nil, 0, false
		}
	}
	if p.next() != ']' || p.next() != ',' {
		return nil, nil, 0, false
	}
	ticks, end := p.field(maxTicks)
	if end != ']' || ticks < 0 || skipSpace(data, p.pos) != len(data) {
		return nil, nil, 0, false
	}
	return state, schedule, ticks, true
}
