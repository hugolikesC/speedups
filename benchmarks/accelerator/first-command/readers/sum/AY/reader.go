// Package parser reads named tables of bounded integer quadruples.
package parser

import "bytes"

const (
	maxBytes = 8 << 20
	maxRows  = 16384
)

func spaces(data []byte, p int) int {
	for p < len(data) {
		switch data[p] {
		case ' ', '\t', '\r', '\n':
			p++
		default:
			return p
		}
	}
	return p
}

func nibble(c byte) byte {
	if c >= '0' && c <= '9' {
		return c - '0'
	}
	c |= 0x20
	if c >= 'a' && c <= 'f' {
		return c - 'a' + 10
	}
	return 16
}

// keyEnd compares directly with a supplied ASCII identifier. Of the JSON
// escapes, only a Unicode escape can encode an identifier character.
// The opening quote has already been consumed.
func keyEnd(data []byte, p int, name string) int {
	if len(name) >= len(data)-p {
		return -1
	}
	for j := 0; j < len(name); j++ {
		if p >= len(data) {
			return -1
		}
		c := data[p]
		p++
		if c == '\\' {
			if len(data)-p < 5 || data[p] != 'u' || data[p+1] != '0' || data[p+2] != '0' {
				return -1
			}
			hi, lo := nibble(data[p+3]), nibble(data[p+4])
			if hi > 7 || lo > 15 {
				return -1
			}
			c = hi<<4 | lo
			p += 5
		}
		if c != name[j] {
			return -1
		}
	}
	if p >= len(data) || data[p] != '"' {
		return -1
	}
	return p + 1
}

// readRow returns the first byte after the closing bracket, or -1.
func readRow(data []byte, p int, dst *[4]int64) int {
	if p >= len(data) || data[p] != '[' {
		return -1
	}
	p++
	for field := 0; field < 4; field++ {
		p = spaces(data, p)
		if p >= len(data) {
			return -1
		}
		sign := int64(1)
		if data[p] == '-' {
			sign = -1
			p++
			if p == len(data) {
				return -1
			}
		}
		first := data[p] - '0'
		if first > 9 {
			return -1
		}
		p++
		value := int64(first)
		if first != 0 {
			// At most six further digits can belong to this magnitude.
			// Any excess digit fails the delimiter check, as does a
			// second digit after an initial zero.
			for _, c := range data[p:min(len(data), p+6)] {
				d := c - '0'
				if d > 9 {
					break
				}
				value = value*10 + int64(d)
				p++
			}
			if value > 1_000_000 {
				return -1
			}
		}
		p = spaces(data, p)
		if p >= len(data) || data[p] != ",,,]"[field] {
			return -1
		}
		dst[field] = sign * value
		p++
	}
	return p
}

// readTable starts immediately after the outer opening bracket.
func readTable(data []byte, p int) ([][4]int64, int) {
	p = spaces(data, p)
	if p < len(data) && data[p] == ']' {
		return [][4]int64{}, p + 1
	}
	var first [4]int64
	p = readRow(data, p, &first)
	if p < 0 {
		return nil, -1
	}
	p = spaces(data, p)
	if p == len(data) {
		return nil, -1
	}
	if data[p] == ']' {
		return [][4]int64{first}, p + 1
	}
	if data[p] != ',' {
		return nil, -1
	}

	// There are no quoted strings in a valid table. Every '[' before
	// the next key therefore starts one additional row. Its comma and
	// shortest possible row occupy ten bytes.
	rest := data[p:]
	if end := bytes.IndexByte(rest, '"'); end >= 0 {
		rest = rest[:end]
	}
	more := bytes.Count(rest, []byte{'['})
	if more == 0 || more >= maxRows || more*10+1 > len(rest) {
		return nil, -1
	}
	rows := make([][4]int64, more+1)
	rows[0] = first
	for j := 1; j < len(rows); j++ {
		if p >= len(data) || data[p] != ',' {
			return nil, -1
		}
		p = readRow(data, spaces(data, p+1), &rows[j])
		if p < 0 {
			return nil, -1
		}
		p = spaces(data, p)
	}
	if p >= len(data) || data[p] != ']' {
		return nil, -1
	}
	return rows, p + 1
}

// Read returns one table per expected identifier, in the caller's order.
// On malformed input it discards every partial result.
func Read(data []byte, names []string) ([][][4]int64, bool) {
	if len(data) > maxBytes || len(names) == 0 || len(names) > 5 {
		return nil, false
	}
	p := spaces(data, 0)
	if p == len(data) || data[p] != '{' {
		return nil, false
	}
	p++
	tables := make([][][4]int64, len(names))
	for member := range names {
		p = spaces(data, p)
		if p == len(data) || data[p] != '"' {
			return nil, false
		}
		slot := -1
		for j, name := range names {
			if tables[j] != nil {
				continue
			}
			if end := keyEnd(data, p+1, name); end >= 0 {
				slot, p = j, end
				break
			}
		}
		if slot < 0 {
			return nil, false
		}
		p = spaces(data, p)
		if p == len(data) || data[p] != ':' {
			return nil, false
		}
		p = spaces(data, p+1)
		if p == len(data) || data[p] != '[' {
			return nil, false
		}
		rows, end := readTable(data, p+1)
		if end < 0 {
			return nil, false
		}
		tables[slot] = rows
		p = spaces(data, end)
		delimiter := byte(',')
		if member+1 == len(names) {
			delimiter = '}'
		}
		if p == len(data) || data[p] != delimiter {
			return nil, false
		}
		p++
	}
	if spaces(data, p) != len(data) {
		return nil, false
	}
	return tables, true
}
