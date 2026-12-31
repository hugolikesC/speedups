// Package parser decodes named tables of four signed integers per row.
package parser

import "bytes"

func space(c byte) bool {
	return c == ' ' || c == '\t' || c == '\n' || c == '\r'
}

func left(s []byte) []byte {
	for len(s) != 0 && space(s[0]) {
		s = s[1:]
	}
	return s
}

func right(s []byte) []byte {
	for len(s) != 0 && space(s[len(s)-1]) {
		s = s[:len(s)-1]
	}
	return s
}

func hexDigit(c byte) byte {
	if c-'0' < 10 {
		return c - '0'
	}
	c |= 0x20
	if c-'a' < 6 {
		return c - 'a' + 10
	}
	return 255
}

// An ASCII identifier can contain only literal bytes and \u00XX escapes.
// Every short JSON escape would decode to a non-identifier character.
func matches(raw []byte, name string) bool {
	if len(raw) == len(name) {
		return string(raw) == name
	}
	if len(raw) < len(name) || (len(raw)-len(name))%5 != 0 {
		return false
	}
	for j := 0; j < len(name); j++ {
		if len(raw) == 0 {
			return false
		}
		if raw[0] == name[j] {
			raw = raw[1:]
			continue
		}
		if len(raw) < 6 || raw[0] != '\\' || raw[1] != 'u' || raw[2] != '0' || raw[3] != '0' {
			return false
		}
		hi, lo := hexDigit(raw[4]), hexDigit(raw[5])
		if hi > 7 || lo > 15 || (hi<<4|lo) != name[j] {
			return false
		}
		raw = raw[6:]
	}
	return len(raw) == 0
}

func readRows(src []byte, dst [][4]int64) bool {
	for i := range dst {
		if i != 0 {
			src = left(src)
			if len(src) == 0 || src[0] != ',' {
				return false
			}
			src = left(src[1:])
		}
		if len(src) < 9 || src[0] != '[' {
			return false
		}

		// A compact row of four individual digits has a fixed layout.
		if src[2] == ',' && src[4] == ',' && src[6] == ',' && src[8] == ']' {
			a, b, c, d := src[1]-'0', src[3]-'0', src[5]-'0', src[7]-'0'
			if a < 10 && b < 10 && c < 10 && d < 10 {
				dst[i] = [4]int64{int64(a), int64(b), int64(c), int64(d)}
				src = src[9:]
				continue
			}
		}

		src = src[1:]
		for col := range 4 {
			src = left(src)
			if len(src) == 0 {
				return false
			}
			neg := src[0] == '-'
			if neg {
				src = src[1:]
			}
			if len(src) == 0 || src[0]-'0' > 9 {
				return false
			}
			v := int64(src[0] - '0')
			src = src[1:]
			// Zero must be followed immediately by whitespace or the
			// required delimiter. Every other prefix is bounded by 10^6.
			if v != 0 {
				for len(src) > 0 && src[0]-'0' < 10 {
					v = 10*v + int64(src[0]-'0')
					if v > 1_000_000 {
						return false
					}
					src = src[1:]
				}
			}
			src = left(src)
			if len(src) == 0 || src[0] != ",,,]"[col] {
				return false
			}
			src = src[1:]
			if neg {
				v = -v
			}
			dst[i][col] = v
		}
	}
	return len(left(src)) == 0
}

// Read returns tables in the caller's name order. It never changes data
// or names, and a rejected document exposes no partially decoded rows.
func Read(data []byte, names []string) ([][][4]int64, bool) {
	if len(data) > 8<<20 || len(names) < 1 || len(names) > 5 {
		return nil, false
	}
	s := right(left(data))
	if len(s) < 2 || s[0] != '{' || s[len(s)-1] != '}' {
		return nil, false
	}
	s = s[1 : len(s)-1]

	// Split on the next key's opening quote. Neither a numeric table nor
	// a valid encoded identifier can contain an interior quote.
	var bodies [5][]byte
	var counts [5]int
	seen, total := 0, 0
	for field := range names {
		s = left(s)
		if len(s) < 2 || s[0] != '"' {
			return nil, false
		}
		size := bytes.IndexByte(s[1:], '"')
		if size <= 0 {
			return nil, false
		}
		key := s[1 : 1+size]
		index := -1
		for j, name := range names {
			if matches(key, name) {
				index = j
				break
			}
		}
		if index < 0 || seen&(1<<index) != 0 {
			return nil, false
		}
		seen |= 1 << index
		s = left(s[2+size:])
		if len(s) == 0 || s[0] != ':' {
			return nil, false
		}
		s = left(s[1:])
		table := s
		if field+1 < len(names) {
			split := bytes.IndexByte(s, '"')
			if split < 0 {
				return nil, false
			}
			table = right(s[:split])
			if len(table) == 0 || table[len(table)-1] != ',' {
				return nil, false
			}
			table = table[:len(table)-1]
			s = s[split:]
		}
		table = right(table)
		if len(table) < 2 || table[0] != '[' || table[len(table)-1] != ']' {
			return nil, false
		}
		body := left(table[1 : len(table)-1])
		count := bytes.Count(body, []byte{'['})
		if count > 16384 || len(body) < 10*count-1 || (count == 0 && len(body) != 0) {
			return nil, false
		}
		bodies[index], counts[index] = body, count
		total += count
	}

	arena := make([][4]int64, total)
	result := make([][][4]int64, len(names))
	start := 0
	for j := range result {
		stop := start + counts[j]
		result[j] = arena[start:stop:stop]
		if !readRows(bodies[j], result[j]) {
			return nil, false
		}
		start = stop
	}
	return result, true
}
