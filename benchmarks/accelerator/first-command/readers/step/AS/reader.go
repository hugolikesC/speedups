// Package parser reads bounded affine schedules from a single JSON array.
package parser

import "bytes"

const (
	maximumBytes = 128 << 10
	maximumCount = 16
	maximumEntry = 1_000_000
	maximumTicks = 1_000_000_000_000_000
)

type reader struct{ rest []byte }

func spaces(b []byte) []byte {
	for len(b) != 0 {
		switch b[0] {
		case ' ', '\t', '\n', '\r':
			b = b[1:]
		default:
			return b
		}
	}
	return b
}

// Only called where a particular punctuation byte is required.
func (p *reader) token() byte {
	b := p.rest
	if len(b) > 0 && b[0] <= ' ' {
		b = spaces(b)
	}
	if len(b) == 0 {
		return 0
	}
	p.rest = b[1:]
	return b[0]
}

// Every number must be followed by a comma or a close bracket. Consume
// both bytes together for the common one-digit entries in compact rows.
func (p *reader) item() (int64, byte) {
	b := p.rest
	if len(b) >= 2 && b[0]-'0' <= 9 && (b[1] == ',' || b[1] == ']') {
		p.rest = b[2:]
		return int64(b[0] - '0'), b[1]
	}
	return p.fullItem()
}

func (p *reader) fullItem() (int64, byte) {
	b := spaces(p.rest)
	neg := len(b) > 0 && b[0] == '-'
	if neg {
		b = b[1:]
	}
	if len(b) < 2 || b[0]-'0' > 9 {
		return 0, 0
	}
	v := int64(b[0] - '0')
	i := 1
	if v != 0 {
		for i < len(b) {
			d := b[i] - '0'
			if d > 9 {
				break
			}
			// 16 decimal digits fit in int64. A 17th is never legal.
			if i == 16 {
				return 0, 0
			}
			v = 10*v + int64(d)
			i++
		}
	}
	// This also rejects any further digits after a leading zero.
	b = spaces(b[i:])
	if len(b) == 0 || (b[0] != ',' && b[0] != ']') {
		return 0, 0
	}
	if neg {
		v = -v
	}
	p.rest = b[1:]
	return v, b[0]
}

// Each matrix needs one opening bracket plus one per row. With one
// digit per field, m matrices and the final ticks need at least
// 2*m*(d+1)^2 + 3 bytes after the schedule's opening bracket.
func matrixCount(b []byte, d int) int {
	stride := d + 1
	minimum := 2 * stride * stride
	if len(b) < minimum+3 {
		return 0
	}
	if len(b) < 2*minimum+3 {
		return 1
	}
	opens := bytes.Count(b, []byte{'['})
	m := opens / stride
	if m < 1 || m > maximumCount || m*stride != opens || len(b) < m*minimum+3 {
		return 0
	}
	return m
}

// With at most two rows, d <= 2 and the state and cells need at most
// eight numbers. The short case keeps all three storage areas together.
type compact struct {
	numbers  [8]int64
	rows     [2][]int64
	schedule [2][][]int64
}

func storage(d, m int) ([]int64, [][]int64, [][][]int64) {
	rows := m * d
	values := d + rows*(d+1)
	if rows <= 2 {
		s := new(compact)
		return s.numbers[:values:values], s.rows[:rows:rows], s.schedule[:m:m]
	}
	return make([]int64, values), make([][]int64, rows), make([][][]int64, m)
}

// Read accepts exactly [state,schedule,ticks] and never writes to data.
func Read(data []byte) ([]int64, [][][]int64, int64, bool) {
	if len(data) < 17 || len(data) > maximumBytes {
		return nil, nil, 0, false
	}
	p := reader{rest: data}
	if p.token() != '[' || p.token() != '[' {
		return nil, nil, 0, false
	}
	var state [maximumCount]int64
	d := 0
	for {
		if d == len(state) {
			return nil, nil, 0, false
		}
		v, sep := p.item()
		if sep == 0 || v < -maximumEntry || v > maximumEntry {
			return nil, nil, 0, false
		}
		state[d] = v
		d++
		if sep == ']' {
			break
		}
	}
	if p.token() != ',' || p.token() != '[' {
		return nil, nil, 0, false
	}
	m := matrixCount(p.rest, d)
	if m == 0 {
		return nil, nil, 0, false
	}
	numbers, rows, schedule := storage(d, m)
	copy(numbers[:d], state[:d])
	offset := d
	for k := range schedule {
		if (k > 0 && p.token() != ',') || p.token() != '[' {
			return nil, nil, 0, false
		}
		end := (k + 1) * d
		matrix := rows[k*d : end : end]
		schedule[k] = matrix
		for i := range matrix {
			if (i > 0 && p.token() != ',') || p.token() != '[' {
				return nil, nil, 0, false
			}
			stop := offset + d + 1
			row := numbers[offset:stop:stop]
			matrix[i] = row
			offset = stop
			for j := range row {
				v, sep := p.item()
				if v < -maximumEntry || v > maximumEntry ||
					(j < d && sep != ',') || (j == d && sep != ']') {
					return nil, nil, 0, false
				}
				row[j] = v
			}
		}
		if p.token() != ']' {
			return nil, nil, 0, false
		}
	}
	if p.token() != ']' || p.token() != ',' {
		return nil, nil, 0, false
	}
	ticks, sep := p.item()
	if sep != ']' || ticks < 0 || ticks > maximumTicks || len(spaces(p.rest)) != 0 {
		return nil, nil, 0, false
	}
	return numbers[:d:d], schedule, ticks, true
}
