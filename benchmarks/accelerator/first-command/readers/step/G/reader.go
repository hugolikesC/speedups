// Package parser reads a bounded integer state, schedule and tick count.
package parser

import "bytes"

const (
	maxBytes           = 128 << 10
	maxDimension       = 16
	maxPeriod          = 16
	maxEntry     int64 = 1_000_000
	maxTicks     int64 = 1_000_000_000_000_000
)

type cursor struct {
	data []byte
	at   int
}

func (r *cursor) spaces() {
	for r.at < len(r.data) {
		switch r.data[r.at] {
		case ' ', '\t', '\r', '\n':
			r.at++
		default:
			return
		}
	}
}

func (r *cursor) token() byte {
	r.spaces()
	if r.at == len(r.data) {
		return 0
	}
	ch := r.data[r.at]
	r.at++
	return ch
}

// integer consumes exactly one signed decimal token. After a leading zero
// the caller must see a delimiter, so further digits cannot be accepted.
func (r *cursor) integer(limit int64) (int64, bool) {
	ch := r.token()
	negative := ch == '-'
	if negative {
		if r.at == len(r.data) {
			return 0, false
		}
		ch = r.data[r.at]
		r.at++
	}
	digit := ch - '0'
	if digit > 9 {
		return 0, false
	}
	value := int64(digit)
	if digit != 0 {
		for r.at < len(r.data) {
			digit = r.data[r.at] - '0'
			if digit > 9 {
				break
			}
			// The old value is at most 10^15, so this fits in int64.
			value = value*10 + int64(digit)
			if value > limit {
				return 0, false
			}
			r.at++
		}
	}
	if negative {
		value = -value
	}
	return value, true
}

// list returns zero on any error. A valid list is never empty.
func (r *cursor) list(dst []int64) int {
	if r.token() != '[' {
		return 0
	}
	data := r.data
	for col := range dst {
		pos := r.at
		// Compact rows commonly contain a single digit and a separator.
		if pos+1 < len(data) && data[pos]-'0' <= 9 &&
			(data[pos+1] == ',' || data[pos+1] == ']') {
			dst[col] = int64(data[pos] - '0')
			r.at = pos + 2
			if data[pos+1] == ']' {
				return col + 1
			}
			continue
		}

		v, ok := r.integer(maxEntry)
		if !ok {
			return 0
		}
		dst[col] = v
		switch r.token() {
		case ']':
			return col + 1
		case ',':
		default:
			return 0
		}
	}
	return 0
}

// Read validates the whole document. Failed reads expose no partial values.
func Read(data []byte) ([]int64, [][][]int64, int64, bool) {
	if len(data) > maxBytes {
		return nil, nil, 0, false
	}
	r := cursor{data: data}
	if r.token() != '[' {
		return nil, nil, 0, false
	}
	var initial [maxDimension]int64
	d := r.list(initial[:])
	if d == 0 || r.token() != ',' || r.token() != '[' {
		return nil, nil, 0, false
	}

	// A valid suffix has one opening bracket per matrix and one per row.
	// A matrix of zeroes plus its following delimiter needs 2*(d+1)^2
	// bytes. The trailing comma, shortest tick count and final ] need three.
	rest := data[r.at:]
	width := d + 1
	opens := bytes.Count(rest, []byte{'['})
	if opens < width || opens > maxPeriod*width || opens%width != 0 ||
		len(rest) < 2*opens*width+3 {
		return nil, nil, 0, false
	}
	period := opens / width
	rowCount := period * d
	values := make([]int64, d+rowCount*width)
	pos := d
	for step := 0; step < period; step++ {
		if (step > 0 && r.token() != ',') || r.token() != '[' {
			return nil, nil, 0, false
		}
		for row := 0; row < d; row++ {
			if (row > 0 && r.token() != ',') || r.list(values[pos:pos+width]) != width {
				return nil, nil, 0, false
			}
			pos += width
		}
		if r.token() != ']' {
			return nil, nil, 0, false
		}
	}
	if r.token() != ']' || r.token() != ',' {
		return nil, nil, 0, false
	}
	ticks, ok := r.integer(maxTicks)
	if !ok || ticks < 0 || r.token() != ']' {
		return nil, nil, 0, false
	}
	r.spaces()
	if r.at != len(data) {
		return nil, nil, 0, false
	}

	// Build slice headers only after successful validation. Clip capacity
	// at every boundary so append cannot overwrite a neighboring slice.
	copy(values, initial[:d])
	rows := make([][]int64, rowCount)
	schedule := make([][][]int64, period)
	pos = d
	for i := range rows {
		end := pos + width
		rows[i] = values[pos:end:end]
		pos = end
	}
	for i := range schedule {
		first := i * d
		schedule[i] = rows[first : first+d : first+d]
	}
	return values[:d:d], schedule, ticks, true
}
