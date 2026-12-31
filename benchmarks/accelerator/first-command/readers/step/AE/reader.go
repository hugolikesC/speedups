package parser

import "bytes"

const (
	inputLimit = 128 << 10
	maxState   = 16
	maxPeriod  = 16
	entryLimit = 1_000_000
	tickLimit  = 1_000_000_000_000_000
)

type cursor struct {
	data []byte
	pos  int
}

// Leave any non-JSON whitespace in place for the grammar to reject.
func skip(data []byte, i int) int {
	for i < len(data) {
		switch data[i] {
		case ' ', '\t', '\r', '\n':
			i++
		default:
			return i
		}
	}
	return i
}

func (r *cursor) take(want byte) bool {
	i := r.pos
	if i < len(r.data) && r.data[i] == want {
		r.pos = i + 1
		return true
	}
	i = skip(r.data, i)
	if i == len(r.data) || r.data[i] != want {
		return false
	}
	r.pos = i + 1
	return true
}

// number consumes one integer and its following separator. The callers
// accept only ',' or ']', so a zero byte always signals failure.
func (r *cursor) number(limit int64) (int64, byte) {
	data, i := r.data, r.pos
	if i < len(data) && data[i] <= ' ' {
		i = skip(data, i)
	}
	if i == len(data) {
		return 0, 0
	}
	neg := data[i] == '-'
	if neg {
		i++
		if i == len(data) {
			return 0, 0
		}
	}
	digit := data[i] - '0'
	if digit > 9 {
		return 0, 0
	}
	i++
	value := int64(digit)
	// A leading zero must be followed by a separator, even after '-'.
	// A second digit there will fail the separator check below.
	if digit != 0 {
		for i < len(data) {
			digit = data[i] - '0'
			if digit > 9 {
				break
			}
			// The previous prefix is at most 10^15, so this step fits.
			value = 10*value + int64(digit)
			if value > limit {
				return 0, 0
			}
			i++
		}
	}
	if i < len(data) && data[i] <= ' ' {
		i = skip(data, i)
	}
	if i == len(data) {
		return 0, 0
	}
	sep := data[i]
	if sep != ',' && sep != ']' {
		return 0, 0
	}
	if neg {
		value = -value
	}
	r.pos = i + 1
	return value, sep
}

func (r *cursor) row(dst []int64) bool {
	if !r.take('[') {
		return false
	}
	for j := range dst {
		want := byte(',')
		if j == len(dst)-1 {
			want = ']'
		}
		// Compact rows often have many adjacent zeros and ones. Read
		// exactly two bytes only when they form a complete field.
		i := r.pos
		if i+1 < len(r.data) && r.data[i+1] == want {
			if digit := r.data[i] - '0'; digit <= 9 {
				dst[j] = int64(digit)
				r.pos = i + 2
				continue
			}
		}
		value, sep := r.number(entryLimit)
		if sep != want {
			return false
		}
		dst[j] = value
	}
	return true
}

// Read decodes a state, a periodic affine schedule and a tick count.
// It consumes the entire input and never returns partial results.
func Read(data []byte) ([]int64, [][][]int64, int64, bool) {
	if len(data) < 17 || len(data) > inputLimit {
		return nil, nil, 0, false
	}
	r := cursor{data: data}
	if !r.take('[') || !r.take('[') {
		return nil, nil, 0, false
	}
	var initial [maxState]int64
	d := 0
	for {
		if d == maxState {
			return nil, nil, 0, false
		}
		value, sep := r.number(entryLimit)
		if sep == 0 {
			return nil, nil, 0, false
		}
		initial[d] = value
		d++
		if sep == ']' {
			break
		}
	}
	if !r.take(',') || !r.take('[') {
		return nil, nil, 0, false
	}

	// A matrix and its next separator require at least 2*(d+1)^2
	// bytes. The remaining suffix after those separators is ",0]".
	width := d + 1
	minimum := 2 * width * width
	remaining := len(data) - r.pos - 3
	if remaining < minimum {
		return nil, nil, 0, false
	}
	period := 1
	if remaining >= 2*minimum {
		// Count one '[' per matrix and one per row. This only sizes
		// storage. All brackets and row widths are checked below.
		opens := bytes.Count(data[r.pos:], []byte{'['})
		period = opens / width
		if opens%width != 0 || period < 1 || period > maxPeriod || period*minimum > remaining {
			return nil, nil, 0, false
		}
	}

	// Three output buffers, with every view capped at its own boundary.
	cells := make([]int64, d+period*d*width)
	copy(cells, initial[:d])
	rows := make([][]int64, period*d)
	schedule := make([][][]int64, period)
	offset := d
	for k := range schedule {
		if (k > 0 && !r.take(',')) || !r.take('[') {
			return nil, nil, 0, false
		}
		stop := (k + 1) * d
		matrix := rows[k*d : stop : stop]
		for j := range matrix {
			if j > 0 && !r.take(',') {
				return nil, nil, 0, false
			}
			end := offset + width
			row := cells[offset:end:end]
			if !r.row(row) {
				return nil, nil, 0, false
			}
			matrix[j] = row
			offset = end
		}
		if !r.take(']') {
			return nil, nil, 0, false
		}
		schedule[k] = matrix
	}
	if !r.take(']') || !r.take(',') {
		return nil, nil, 0, false
	}
	ticks, sep := r.number(tickLimit)
	if sep != ']' || ticks < 0 || skip(data, r.pos) != len(data) {
		return nil, nil, 0, false
	}
	return cells[:d:d], schedule, ticks, true
}
