// Package parser reads a bounded object of named four-column tables.
package parser

import "bytes"

const (
	maxInput   = 8 << 20
	maxRows    = 16384
	separators = ",,,]"
)

// space stops at any byte outside the four JSON whitespace characters.
func space(data []byte, i int) int {
	for i < len(data) {
		switch data[i] {
		case ' ', '\t', '\n', '\r':
			i++
		default:
			return i
		}
	}
	return i
}

// token accepts one punctuation byte, optionally preceded by whitespace.
func token(data []byte, i int, want byte) int {
	if i < len(data) && data[i] == want {
		return i + 1
	}
	i = space(data, i)
	if i < len(data) && data[i] == want {
		return i + 1
	}
	return -1
}

func nibble(c byte) byte {
	if c-'0' <= 9 {
		return c - '0'
	}
	if lower := (c | 32) - 'a'; lower <= 5 {
		return lower + 10
	}
	return 255
}

// data starts just after the opening quote. Of the JSON escapes only
// \u00XX can produce an ASCII identifier character. Compare as we go.
func escapedKey(data []byte, name string) int {
	i := 0
	for j := 0; j < len(name); j++ {
		if i >= len(data) {
			return -1
		}
		c := data[i]
		i++
		if c == '\\' {
			if len(data)-i < 5 || data[i] != 'u' || data[i+1] != '0' || data[i+2] != '0' {
				return -1
			}
			hi, lo := nibble(data[i+3]), nibble(data[i+4])
			if hi > 7 || lo > 15 {
				return -1
			}
			c = hi<<4 | lo
			i += 5
		}
		if c != name[j] {
			return -1
		}
	}
	if i >= len(data) || data[i] != '"' {
		return -1
	}
	return i + 1
}

func key(data []byte, names []string) (int, int) {
	for index, name := range names {
		n := len(name)
		if n < len(data) && data[n] == '"' && string(data[:n]) == name {
			return index, n + 1
		}
	}
	for index, name := range names {
		if width := escapedKey(data, name); width > 0 {
			return index, width
		}
	}
	return -1, 0
}

// number starts exactly at the sign or first digit. Read a single zero
// or at most seven digits, so the accumulator is below ten million.
// Both callers require punctuation next, rejecting any further digit.
func number(data []byte, i int) (int64, int) {
	if i >= len(data) {
		return 0, -1
	}
	negative := data[i] == '-'
	if negative {
		i++
		if i == len(data) {
			return 0, -1
		}
	}
	first := data[i] - '0'
	if first > 9 {
		return 0, -1
	}
	i++
	if first == 0 {
		return 0, i
	}
	value := int64(first)
	stop := min(len(data), i+6)
	for _, c := range data[i:stop] {
		digit := c - '0'
		if digit > 9 {
			break
		}
		value = 10*value + int64(digit)
		i++
	}
	if value > 1000000 {
		return 0, -1
	}
	if negative {
		value = -value
	}
	return value, i
}

// Compact fields never call a whitespace scanner.
func compactRow(data []byte, i int, dst *[4]int64) int {
	for col := range dst {
		value, next := number(data, i)
		if next < 0 || next >= len(data) || data[next] != separators[col] {
			return -1
		}
		dst[col] = value
		i = next + 1
	}
	return i
}

func spacedRow(data []byte, i int, dst *[4]int64) int {
	for col := range dst {
		value, next := number(data, space(data, i))
		if next < 0 {
			return -1
		}
		i = token(data, next, separators[col])
		if i < 0 {
			return -1
		}
		dst[col] = value
	}
	return i
}

// table starts just after the outer '['. Only another key can introduce
// a quote after a valid row. Count openings to reserve one bounded slice.
func table(data []byte, i int, last bool) ([][4]int64, int) {
	i = space(data, i)
	if i >= len(data) {
		return nil, -1
	}
	if data[i] == ']' {
		return [][4]int64{}, i + 1
	}
	if data[i] != '[' {
		return nil, -1
	}
	span := data[i:]
	if !last {
		end := bytes.IndexByte(span, '"')
		if end < 0 {
			return nil, -1
		}
		span = span[:end]
	}
	// A minimal row with a following separator costs ten bytes. One
	// more is needed for the object comma or closing brace.
	count := 1
	if len(span) >= 21 {
		count = bytes.Count(span, []byte{'['})
	}
	if count > maxRows || len(span) < 10*count+1 {
		return nil, -1
	}
	rows := make([][4]int64, count)
	compact := true
	i++ // the first row opener was checked above
	for r := range rows {
		if r != 0 {
			if i+1 < len(data) && data[i] == ',' && data[i+1] == '[' {
				i += 2
			} else {
				i = token(data, i, ',')
				if i < 0 {
					return nil, -1
				}
				i = token(data, i, '[')
				if i < 0 {
					return nil, -1
				}
			}
		}
		if compact {
			if next := compactRow(data, i, &rows[r]); next >= 0 {
				i = next
				continue
			}
			// Retry from the same field boundary, including column zero.
			compact = false
		}
		i = spacedRow(data, i, &rows[r])
		if i < 0 {
			return nil, -1
		}
	}
	i = token(data, i, ']')
	if i < 0 {
		return nil, -1
	}
	return rows, i
}

// Read returns tables in the order of the distinct ASCII identifiers
// supplied by names. All failures return nil and false.
func Read(data []byte, names []string) ([][][4]int64, bool) {
	if len(data) < 8 || len(data) > maxInput || len(names) < 1 || len(names) > 5 {
		return nil, false
	}
	i := token(data, 0, '{')
	if i < 0 {
		return nil, false
	}
	out := make([][][4]int64, len(names))
	for field := range names {
		if field > 0 {
			i = token(data, i, ',')
			if i < 0 {
				return nil, false
			}
		}
		i = token(data, i, '"')
		if i < 0 {
			return nil, false
		}
		slot, width := key(data[i:], names)
		if slot < 0 || out[slot] != nil {
			return nil, false
		}
		i = token(data, i+width, ':')
		if i < 0 {
			return nil, false
		}
		i = token(data, i, '[')
		if i < 0 {
			return nil, false
		}
		out[slot], i = table(data, i, field+1 == len(names))
		if i < 0 {
			return nil, false
		}
	}
	i = token(data, i, '}')
	if i < 0 || space(data, i) != len(data) {
		return nil, false
	}
	return out, true
}
