// Package parser reads a bounded schedule of signed integer matrices.
package parser

import "bytes"

func skipSpace(p []byte) []byte {
	for len(p) > 0 {
		switch p[0] {
		case ' ', '\n', '\r', '\t':
			p = p[1:]
		default:
			return p
		}
	}
	return p
}

// A missing delimiter propagates an empty input to the next required token.
func take(p []byte, want byte) []byte {
	if len(p) != 0 && p[0] == want {
		return p[1:]
	}
	p = skipSpace(p)
	if len(p) == 0 || p[0] != want {
		return nil
	}
	return p[1:]
}

// Each caller requires an immediate delimiter after this number and any
// whitespace. Leaving a surplus digit in the input therefore rejects it.
func number(p []byte, limit int64) (int64, []byte) {
	p = skipSpace(p)
	if len(p) == 0 {
		return 0, nil
	}
	minus := p[0] == '-'
	if minus {
		p = p[1:]
	}
	if len(p) < 2 || p[0]-'0' > 9 {
		return 0, nil
	}
	value := int64(p[0] - '0')
	p = p[1:]
	if value != 0 {
		// Consume at most sixteen digits. Even sixteen nines fit in int64.
		used := 0
		for _, ch := range p[:min(15, len(p))] {
			digit := ch - '0'
			if digit > 9 {
				break
			}
			value = 10*value + int64(digit)
			used++
		}
		p = p[used:]
		if value > limit {
			return 0, nil
		}
		if minus {
			value = -value
		}
	}
	return value, skipSpace(p)
}

// vector accepts the state or a matrix row. The destination caps its length.
func vector(p []byte, dst []int64) ([]byte, int) {
	p = take(p, '[')
	for i := range dst {
		if len(p) < 2 {
			return nil, 0
		}
		// A compact digit and separator need no sign, range or space scan.
		if d := p[0] - '0'; d <= 9 {
			switch p[1] {
			case ',':
				dst[i] = int64(d)
				p = p[2:]
				continue
			case ']':
				dst[i] = int64(d)
				return p[2:], i + 1
			}
		}
		value, rest := number(p, 1000000)
		if len(rest) == 0 {
			return nil, 0
		}
		dst[i] = value
		p = rest[1:]
		if rest[0] == ']' {
			return p, i + 1
		}
		if rest[0] != ',' {
			return nil, 0
		}
	}
	return nil, 0
}

// Read accepts exactly [state, schedule, ticks]. Returned slices have
// independent writable ranges and retain no reference to data.
func Read(data []byte) ([]int64, [][][]int64, int64, bool) {
	if len(data) > 128*1024 {
		return nil, nil, 0, false
	}
	var initial [16]int64
	p, d := vector(take(data, '['), initial[:])
	if d == 0 {
		return nil, nil, 0, false
	}
	p = take(take(p, ','), '[')
	// Every matrix contributes one open bracket plus one per row.
	// This counts dimensions only. The loop still checks every delimiter.
	width := d + 1
	opens := bytes.Count(p, []byte{'['})
	count := opens / width
	if count < 1 || count > 16 || count*width != opens || len(p) < 2*opens*width+3 {
		return nil, nil, 0, false
	}

	cells := make([]int64, d+count*d*width)
	state := cells[:d:d]
	copy(state, initial[:d])
	cells = cells[d:]
	rows := make([][]int64, count*d)
	schedule := make([][][]int64, count)
	for k := range schedule {
		if k != 0 {
			p = take(p, ',')
		}
		p = take(p, '[')
		matrix := rows[:d:d]
		rows = rows[d:]
		for j := range matrix {
			if j != 0 {
				p = take(p, ',')
			}
			row := cells[:width:width]
			cells = cells[width:]
			rest, size := vector(p, row)
			if size != width {
				return nil, nil, 0, false
			}
			matrix[j] = row
			p = rest
		}
		schedule[k] = matrix
		p = take(p, ']')
	}
	p = take(take(p, ']'), ',')
	ticks, rest := number(p, 1000000000000000)
	if ticks < 0 || len(rest) == 0 || rest[0] != ']' || len(skipSpace(rest[1:])) != 0 {
		return nil, nil, 0, false
	}
	return state, schedule, ticks, true
}
