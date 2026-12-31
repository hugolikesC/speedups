// Package parser reads a bounded state, matrix schedule and tick count.
package parser

import "bytes"

type cursor struct {
	data []byte
	at   int
}

func spaces(b []byte, i int) int {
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

func (r *cursor) take(token byte) bool {
	i := r.at
	if i >= len(r.data) {
		return false
	}
	if r.data[i] != token {
		i = spaces(r.data, i)
		if i == len(r.data) || r.data[i] != token {
			return false
		}
	}
	r.at = i + 1
	return true
}

// numbers reads one or more integers up to and including the closing
// bracket. Zero signals failure. The caller has consumed the opening
// bracket or, for the final tick count, the preceding comma.
func (r *cursor) numbers(dst []int64, limit int64) int {
	b, i := r.data, r.at
	for j := range dst {
		if i < len(b) && b[i] <= ' ' {
			i = spaces(b, i)
		}
		if i >= len(b) {
			return 0
		}
		negative := b[i] == '-'
		if negative {
			i++
			if i == len(b) {
				return 0
			}
		}
		first := b[i] - '0'
		if first > 9 {
			return 0
		}
		i++
		value := int64(first)
		// A leading zero must be followed by a delimiter, never a digit.
		if first != 0 {
			for i < len(b) {
				digit := b[i] - '0'
				if digit > 9 {
					break
				}
				// Before multiplying, value is at most 10^15.
				value = value*10 + int64(digit)
				if value > limit {
					return 0
				}
				i++
			}
		}
		if negative {
			value = -value
		}
		dst[j] = value
		if i < len(b) && b[i] <= ' ' {
			i = spaces(b, i)
		}
		if i >= len(b) {
			return 0
		}
		switch b[i] {
		case ']':
			r.at = i + 1
			return j + 1
		case ',':
			i++
		default:
			return 0
		}
	}
	return 0
}

func jobStorage(d, m int) ([]int64, [][]int64, [][][]int64) {
	rows := d * m
	count := d + rows*(d+1)
	if m == 1 && d <= 2 {
		// One object holds the state, one matrix and both levels of
		// slice headers. A two-entry state needs 2 + 2*3 integers.
		tiny := new(struct {
			values   [8]int64
			rows     [2][]int64
			schedule [1][][]int64
		})
		return tiny.values[:count:count], tiny.rows[:rows:rows], tiny.schedule[:]
	}
	return make([]int64, count), make([][]int64, rows), make([][][]int64, m)
}

// Read accepts only [state,schedule,ticks] in the bounded integer format.
// The returned slices have independent ranges and never alias data.
func Read(data []byte) ([]int64, [][][]int64, int64, bool) {
	const entryLimit = 1_000_000
	if len(data) > 128<<10 {
		return nil, nil, 0, false
	}
	r := cursor{data: data}
	if !r.take('[') || !r.take('[') {
		return nil, nil, 0, false
	}
	var initial [16]int64
	d := r.numbers(initial[:], entryLimit)
	if d == 0 || !r.take(',') || !r.take('[') {
		return nil, nil, 0, false
	}

	// Each remaining matrix opens one array and exactly d row arrays.
	// This count sizes storage only. Every delimiter is still required.
	rest := data[r.at:]
	width := d + 1
	opens := bytes.Count(rest, []byte{'['})
	if opens < width || opens > 16*width || opens%width != 0 {
		return nil, nil, 0, false
	}
	m := opens / width
	// A row of single digits needs 2*width+1 bytes. Include separators,
	// matrix brackets, the schedule close and the shortest tick suffix.
	if len(rest) < m*(d*(2*width+2)+2)+3 {
		return nil, nil, 0, false
	}

	values, rows, schedule := jobStorage(d, m)
	state := values[:d:d]
	copy(state, initial[:d])
	offset := d
	for k := range schedule {
		if (k > 0 && !r.take(',')) || !r.take('[') {
			return nil, nil, 0, false
		}
		end := (k + 1) * d
		matrix := rows[k*d : end : end]
		for j := range matrix {
			if (j > 0 && !r.take(',')) || !r.take('[') {
				return nil, nil, 0, false
			}
			row := values[offset : offset+width : offset+width]
			if r.numbers(row, entryLimit) != width {
				return nil, nil, 0, false
			}
			matrix[j] = row
			offset += width
		}
		if !r.take(']') {
			return nil, nil, 0, false
		}
		schedule[k] = matrix
	}
	if !r.take(']') || !r.take(',') {
		return nil, nil, 0, false
	}
	var ticks [1]int64
	if r.numbers(ticks[:], 1_000_000_000_000_000) != 1 || ticks[0] < 0 ||
		spaces(data, r.at) != len(data) {
		return nil, nil, 0, false
	}
	return state, schedule, ticks[0], true
}
