// Package parser reads bounded integer state, schedule and tick arrays.
package parser

import "bytes"

const (
	maxBytes = 128 << 10
	maxSide  = 16
	maxEntry = 1_000_000
	maxTicks = 1_000_000_000_000_000
)

type cursor struct {
	src []byte
	pos int
}

func spaces(src []byte, i int) int {
	for i < len(src) {
		switch src[i] {
		case ' ', '\t', '\r', '\n':
			i++
		default:
			return i
		}
	}
	return i
}

func (p *cursor) take(want byte) bool {
	i := spaces(p.src, p.pos)
	if i == len(p.src) || p.src[i] != want {
		return false
	}
	p.pos = i + 1
	return true
}

// integer consumes the following punctuation too. Each caller verifies
// its exact delimiter, so a zero byte always signals failure.
func (p *cursor) integer(limit int64) (int64, byte) {
	src := p.src
	i := spaces(src, p.pos)
	if i == len(src) {
		return 0, 0
	}
	minus := src[i] == '-'
	if minus {
		i++
		if i == len(src) {
			return 0, 0
		}
	}
	first := src[i] - '0'
	if first > 9 {
		return 0, 0
	}
	value := int64(first)
	i++
	// A leading zero must be followed by whitespace or punctuation.
	// Another digit will fail the caller's delimiter check.
	if first != 0 {
		for i < len(src) {
			digit := src[i] - '0'
			if digit > 9 {
				break
			}
			// The previous magnitude is at most 10^15, so even a
			// rejected next digit cannot overflow signed arithmetic.
			value = value*10 + int64(digit)
			if value > limit {
				return 0, 0
			}
			i++
		}
	}
	i = spaces(src, i)
	if i == len(src) {
		return 0, 0
	}
	if minus {
		value = -value
	}
	p.pos = i + 1
	return value, src[i]
}

// The cursor is just past the opening schedule bracket. Each matrix has
// width opening brackets and needs at least 2*width*width-1 bytes.
func (p *cursor) matrixCount(width int) int {
	rest := p.src[p.pos:]
	stride := 2 * width * width
	// The shortest suffix after all matrices is "],0]". The stride
	// includes one separator per matrix, including the last one.
	if len(rest) < stride+3 {
		return 0
	}
	if len(rest) < 2*stride+3 {
		return 1
	}
	opens := bytes.Count(rest, []byte{'['})
	count := opens / width
	if count < 1 || count > maxSide || count*width != opens || len(rest) < count*stride+3 {
		return 0
	}
	return count
}

func (p *cursor) fill(schedule [][][]int64, rows [][]int64, values []int64, d int) bool {
	width := d + 1
	for s := range schedule {
		if (s != 0 && !p.take(',')) || !p.take('[') {
			return false
		}
		matrix := rows[:d:d]
		rows = rows[d:]
		schedule[s] = matrix
		for r := range matrix {
			if (r != 0 && !p.take(',')) || !p.take('[') {
				return false
			}
			row := values[:width:width]
			values = values[width:]
			matrix[r] = row
			for j := range row {
				want := byte(',')
				if j == d {
					want = ']'
				}
				// Compact matrices often consist mostly of single digits.
				// Confirm both bytes before skipping the full decimal reader.
				if i := p.pos; i+1 < len(p.src) && p.src[i+1] == want {
					if digit := p.src[i] - '0'; digit <= 9 {
						row[j] = int64(digit)
						p.pos = i + 2
						continue
					}
				}
				x, end := p.integer(maxEntry)
				if end != want {
					return false
				}
				row[j] = x
			}
		}
		if !p.take(']') {
			return false
		}
	}
	return p.take(']')
}

// Read parses exactly one bounded array, without retaining the input bytes.
func Read(data []byte) ([]int64, [][][]int64, int64, bool) {
	if len(data) < 17 || len(data) > maxBytes {
		return nil, nil, 0, false
	}
	p := cursor{src: data}
	if !p.take('[') || !p.take('[') {
		return nil, nil, 0, false
	}
	var initial [maxSide]int64
	d := 0
	for {
		if d == maxSide {
			return nil, nil, 0, false
		}
		x, end := p.integer(maxEntry)
		initial[d] = x
		d++
		if end == ']' {
			break
		}
		if end != ',' {
			return nil, nil, 0, false
		}
	}
	if !p.take(',') || !p.take('[') {
		return nil, nil, 0, false
	}
	count := p.matrixCount(d + 1)
	if count == 0 {
		return nil, nil, 0, false
	}
	numbers := make([]int64, d+count*d*(d+1))
	rows := make([][]int64, count*d)
	schedule := make([][][]int64, count)
	if !p.fill(schedule, rows, numbers[d:], d) || !p.take(',') {
		return nil, nil, 0, false
	}
	ticks, end := p.integer(maxTicks)
	if ticks < 0 || end != ']' || spaces(data, p.pos) != len(data) {
		return nil, nil, 0, false
	}
	state := numbers[:d:d]
	copy(state, initial[:d])
	return state, schedule, ticks, true
}
