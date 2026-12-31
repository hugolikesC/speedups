// Package parser reads one object of named four-column integer tables.
package parser

import "bytes"

type cursor struct {
	data []byte
	pos  int
}

func skipSpace(data []byte, i int) int {
	for i < len(data) {
		switch data[i] {
		case ' ', '\n', '\r', '\t':
			i++
		default:
			return i
		}
	}
	return i
}

// All expected punctuation is nonzero. An exhausted cursor cannot match it.
func (c *cursor) token() byte {
	i := skipSpace(c.data, c.pos)
	if i == len(c.data) {
		return 0
	}
	c.pos = i + 1
	return c.data[i]
}

// Read one escape after the backslash. Only ASCII can match a supplied
// identifier. Its Unicode escape must have the form 00 followed by two
// hex digits, with the first of those digits at most seven.
func escapedASCII(data []byte, i int) (byte, int) {
	if i == len(data) {
		return 0, -1
	}
	code := data[i]
	i++
	switch code {
	case '"', '\\', '/':
		return code, i
	case 'b':
		return '\b', i
	case 'f':
		return '\f', i
	case 'n':
		return '\n', i
	case 'r':
		return '\r', i
	case 't':
		return '\t', i
	case 'u':
		if len(data)-i < 4 || data[i] != '0' || data[i+1] != '0' || data[i+2]-'0' > 7 {
			return 0, -1
		}
		high := data[i+2] - '0'
		low := data[i+3]
		switch {
		case '0' <= low && low <= '9':
			low -= '0'
		case 'A' <= low && low <= 'F':
			low = low - 'A' + 10
		case 'a' <= low && low <= 'f':
			low = low - 'a' + 10
		default:
			return 0, -1
		}
		return high<<4 | low, i + 4
	}
	return 0, -1
}

// Compare decoded characters directly to an expected name. Even a very
// long or malformed key needs no string buffer or lookup table.
func keyEnd(data []byte, i int, name string) int {
	if len(data)-i <= len(name) {
		return -1
	}
	for j := 0; j < len(name); j++ {
		if i == len(data) {
			return -1
		}
		ch := data[i]
		i++
		if ch == '\\' {
			ch, i = escapedASCII(data, i)
			if i < 0 {
				return -1
			}
		} else if ch == '"' || ch < ' ' || ch > 127 {
			return -1
		}
		if ch != name[j] {
			return -1
		}
	}
	if i == len(data) || data[i] != '"' {
		return -1
	}
	return i + 1
}

// A field includes its terminating comma or closing bracket. Reserve one
// byte for that delimiter throughout the scan. The width cap keeps the
// magnitude in int even on 32-bit targets. Extra digits fail the delimiter.
func (c *cursor) field(dest *int64, delim byte) bool {
	data, i := c.data, c.pos
	if len(data)-i < 2 {
		return false
	}
	if d := data[i] - '0'; d <= 9 && data[i+1] == delim {
		*dest = int64(d)
		c.pos = i + 2
		return true
	}
	if data[i] <= ' ' {
		i = skipSpace(data, i)
		if len(data)-i < 2 {
			return false
		}
	}
	neg := data[i] == '-'
	if neg {
		i++
		if len(data)-i < 2 {
			return false
		}
	}
	value := int(data[i] - '0')
	if value > 9 {
		return false
	}
	i++
	if value != 0 {
		stop := min(i+6, len(data)-1)
		for i < stop {
			d := data[i] - '0'
			if d > 9 {
				break
			}
			value = value*10 + int(d)
			i++
		}
		if value > 1_000_000 {
			return false
		}
	}
	if data[i] != delim {
		i = skipSpace(data, i)
		if i == len(data) || data[i] != delim {
			return false
		}
	}
	if neg {
		value = -value
	}
	*dest = int64(value)
	c.pos = i + 1
	return true
}

func (c *cursor) row(out *[4]int64) bool {
	return c.field(&out[0], ',') && c.field(&out[1], ',') &&
		c.field(&out[2], ',') && c.field(&out[3], ']')
}

func (c *cursor) anotherRow() bool {
	i := c.pos
	if len(c.data)-i >= 2 && c.data[i] == ',' && c.data[i+1] == '[' {
		c.pos = i + 2
		return true
	}
	return c.token() == ',' && c.token() == '['
}

func (c *cursor) table(last bool) [][4]int64 {
	if c.token() != '[' {
		return nil
	}
	switch c.token() {
	case ']':
		return [][4]int64{}
	case '[':
	default:
		return nil
	}
	var first [4]int64
	if !c.row(&first) {
		return nil
	}
	switch c.token() {
	case ']':
		return [][4]int64{first}
	case ',':
		if c.token() != '[' {
			return nil
		}
	default:
		return nil
	}

	// The second opening bracket has been consumed. Valid rows contain
	// no quotes, so the next key's quote bounds the remaining row count.
	span := c.data[c.pos:]
	if !last {
		q := bytes.IndexByte(span, '"')
		if q < 0 {
			return nil
		}
		span = span[:q]
	}
	n := 2 + bytes.Count(span, []byte{'['})
	// At minimum each remaining row needs seven bytes for four digits
	// and three commas, plus brackets and structural punctuation.
	if n > 16_384 || len(span) < 10*(n-1) {
		return nil
	}
	rows := make([][4]int64, n)
	rows[0] = first
	if !c.row(&rows[1]) {
		return nil
	}
	for i := 2; i < n; i++ {
		if !c.anotherRow() || !c.row(&rows[i]) {
			return nil
		}
	}
	if c.token() != ']' {
		return nil
	}
	return rows
}

// Read returns the tables in the order of names. An occupied result slot,
// including a nonnil empty table, cannot be used by a second spelling.
func Read(data []byte, names []string) ([][][4]int64, bool) {
	if len(data) < 8 || len(data) > 8<<20 || len(names) == 0 || len(names) > 5 {
		return nil, false
	}
	c := cursor{data: data}
	if c.token() != '{' {
		return nil, false
	}
	tables := make([][][4]int64, len(names))
	for member := range names {
		if member != 0 && c.token() != ',' {
			return nil, false
		}
		if c.token() != '"' {
			return nil, false
		}
		slot := -1
		for j, name := range names {
			if tables[j] == nil {
				if end := keyEnd(data, c.pos, name); end >= 0 {
					c.pos = end
					slot = j
					break
				}
			}
		}
		if slot < 0 || c.token() != ':' {
			return nil, false
		}
		rows := c.table(member+1 == len(names))
		if rows == nil {
			return nil, false
		}
		tables[slot] = rows
	}
	if c.token() != '}' || skipSpace(data, c.pos) != len(data) {
		return nil, false
	}
	return tables, true
}
