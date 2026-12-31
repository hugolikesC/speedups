// Package parser reads bounded arrays of four signed integers.
package parser

import "bytes"

const maxRows = 16384
const maxBytes = 8 << 20

// skip leaves invalid control bytes in place for the token check.
func skip(src []byte, i int) int {
	for i < len(src) {
		c := src[i]
		if c > ' ' || (c != ' ' && c != '\n' && c != '\r' && c != '\t') {
			break
		}
		i++
	}
	return i
}

func hexValue(c byte) int {
	if d := c - '0'; d <= 9 {
		return int(d)
	}
	if d := (c | 32) - 'a'; d <= 5 {
		return int(d) + 10
	}
	return -1
}

// Only ASCII escapes can match an expected identifier.
func escaped(src []byte, i int) (byte, int) {
	if i >= len(src) {
		return 0, -1
	}
	c := src[i]
	i++
	switch c {
	case '"', '\\', '/':
		return c, i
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
		if len(src)-i < 4 || src[i] != '0' || src[i+1] != '0' {
			return 0, -1
		}
		high, low := hexValue(src[i+2]), hexValue(src[i+3])
		if high >= 0 && high < 8 && low >= 0 {
			return byte(high*16 + low), i + 4
		}
	}
	return 0, -1
}

// match starts immediately after the opening quote. A match consumes the
// closing quote too, so a prefix cannot be mistaken for a complete name.
func match(src []byte, i int, name string) int {
	if len(src)-i <= len(name) {
		return -1
	}
	for j := 0; j < len(name); j++ {
		if i >= len(src) {
			return -1
		}
		c := src[i]
		i++
		if c == '\\' {
			c, i = escaped(src, i)
			if i < 0 {
				return -1
			}
		} else if c == '"' || c < ' ' || c > 127 {
			return -1
		}
		if c != name[j] {
			return -1
		}
	}
	if i >= len(src) || src[i] != '"' {
		return -1
	}
	return i + 1
}

// readRows starts inside the table's opening bracket. On failure it
// returns a negative cursor. No caller-owned slice is modified.
func readRows(src []byte, i int, out [][4]int64) (int, int) {
	i = skip(src, i)
	if i < len(src) && src[i] == ']' {
		return i + 1, 0
	}
	n := 0
	for {
		if i >= len(src) || src[i] != '[' || n >= len(out) || n >= maxRows {
			return -1, 0
		}
		i++
		row := &out[n]
		for col := 0; col < 4; col++ {
			i = skip(src, i)
			if i >= len(src) {
				return -1, 0
			}
			neg := src[i] == '-'
			if neg {
				i++
				if i >= len(src) {
					return -1, 0
				}
			}
			digit := src[i] - '0'
			if digit > 9 {
				return -1, 0
			}
			i++
			value := int64(digit)
			// A first zero must be followed by whitespace or the delimiter.
			if digit != 0 {
				for i < len(src) {
					d := src[i] - '0'
					if d > 9 {
						break
					}
					value = 10*value + int64(d)
					if value > 1000000 {
						return -1, 0
					}
					i++
				}
			}
			if neg {
				value = -value
			}
			row[col] = value
			separator := byte(',')
			if col == 3 {
				separator = ']'
			}
			i = skip(src, i)
			if i >= len(src) || src[i] != separator {
				return -1, 0
			}
			i++
		}
		n++
		i = skip(src, i)
		if i >= len(src) {
			return -1, 0
		}
		switch src[i] {
		case ']':
			return i + 1, n
		case ',':
			i = skip(src, i+1)
		default:
			return -1, 0
		}
	}
}

// Read returns independent, capacity-limited slices in the requested order.
// The expected names must be distinct nonempty ASCII identifiers.
func Read(data []byte, names []string) ([][][4]int64, bool) {
	if len(data) > maxBytes || len(names) < 1 || len(names) > 5 {
		return nil, false
	}
	i := skip(data, 0)
	if i >= len(data) || data[i] != '{' {
		return nil, false
	}
	i++

	// Each table and each row opens once. An identifier cannot contain '['.
	// Even the shortest rows need ten bytes each including surrounding syntax.
	count := bytes.Count(data, []byte{'['}) - len(names)
	if count < 0 || count > maxRows*len(names) || count > len(data)/10 {
		return nil, false
	}
	storage := make([][4]int64, count)
	tables := make([][][4]int64, len(names))
	used := 0
	for field := 0; field < len(names); field++ {
		i = skip(data, i)
		if i >= len(data) || data[i] != '"' {
			return nil, false
		}
		key := -1
		for k, name := range names {
			if tables[k] != nil {
				continue
			}
			if end := match(data, i+1, name); end >= 0 {
				key, i = k, end
				break
			}
		}
		if key < 0 {
			return nil, false
		}
		i = skip(data, i)
		if i >= len(data) || data[i] != ':' {
			return nil, false
		}
		i = skip(data, i+1)
		if i >= len(data) || data[i] != '[' {
			return nil, false
		}
		next, length := readRows(data, i+1, storage[used:])
		if next < 0 {
			return nil, false
		}
		stop := used + length
		tables[key] = storage[used:stop:stop]
		used = stop
		i = skip(data, next)
		separator := byte(',')
		if field == len(names)-1 {
			separator = '}'
		}
		if i >= len(data) || data[i] != separator {
			return nil, false
		}
		i++
	}
	if used != count || skip(data, i) != len(data) {
		return nil, false
	}
	return tables, true
}
