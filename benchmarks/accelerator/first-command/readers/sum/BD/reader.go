// Package parser reads named tables of bounded four-integer records.
package parser

import "bytes"

const (
	inputLimit = 8 << 20
	rowLimit   = 16_384
	entryLimit = 1_000_000
)

func white(c byte) bool {
	return c == ' ' || c == '\n' || c == '\r' || c == '\t'
}

// Read reserves a verified '}' as the last byte. None of the token
// readers below consumes that byte, even if the object is malformed.
func skip(data []byte, i int) int {
	for white(data[i]) {
		i++
	}
	return i
}

func hexDigit(c byte) int {
	if c >= '0' && c <= '9' {
		return int(c - '0')
	}
	c |= 0x20
	if c >= 'a' && c <= 'f' {
		return int(c-'a') + 10
	}
	return -1
}

// Only Unicode escapes of ASCII bytes can spell an escaped identifier.
// All JSON short escapes decode to punctuation or control bytes.
func sameEscaped(raw []byte, name string) bool {
	i := 0
	for j := 0; j < len(name); j++ {
		if i == len(raw) {
			return false
		}
		if raw[i] != '\\' {
			if raw[i] != name[j] {
				return false
			}
			i++
			continue
		}
		if len(raw)-i < 6 || raw[i+1] != 'u' || raw[i+2] != '0' || raw[i+3] != '0' {
			return false
		}
		hi, lo := hexDigit(raw[i+4]), hexDigit(raw[i+5])
		if hi < 0 || lo < 0 || hi*16+lo != int(name[j]) {
			return false
		}
		i += 6
	}
	return i == len(raw)
}

func keyIndex(raw []byte, names []string) int {
	for k, name := range names {
		extra := len(raw) - len(name)
		if extra == 0 {
			if string(raw) == name {
				return k
			}
		} else if extra > 0 && extra%5 == 0 && sameEscaped(raw, name) {
			return k
		}
	}
	return -1
}

// table starts just inside the outer array. The next key quote (or
// the final brace) bounds a sizing pass, not the subsequent validation.
func table(data []byte, i int, last bool) ([][4]int64, int) {
	i = skip(data, i)
	if data[i] == ']' {
		return [][4]int64{}, i + 1
	}
	if data[i] != '[' {
		return nil, 0
	}
	end := len(data) - 1
	if !last {
		k := bytes.IndexByte(data[i:], '"')
		if k < 0 {
			return nil, 0
		}
		end = i + k
	}
	count := bytes.Count(data[i:end], []byte{'['})
	// At least [0,0,0,0] and one separator or closer per record.
	if count == 0 || count > rowLimit || end-i < 10*count {
		return nil, 0
	}
	rows := make([][4]int64, count)
	for j := range rows {
		if j != 0 {
			if data[i] != ',' {
				return nil, 0
			}
			i = skip(data, i+1)
		}
		if data[i] != '[' {
			return nil, 0
		}
		i++
		for col := 0; col < 4; col++ {
			if data[i] <= ' ' {
				i = skip(data, i)
			}
			neg := data[i] == '-'
			if neg {
				i++
			}
			first := data[i] - '0'
			if first > 9 {
				return nil, 0
			}
			value := int64(first)
			i++
			want := ",,,]"[col]
			if data[i] != want {
				// A zero ends the number. Otherwise stop at the first
				// non-digit or at seven digits, then require punctuation.
				if first != 0 {
					limit := i + 6
					for i < limit {
						digit := data[i] - '0'
						if digit > 9 {
							break
						}
						value = 10*value + int64(digit)
						i++
					}
					if value > entryLimit {
						return nil, 0
					}
				}
				if data[i] <= ' ' {
					i = skip(data, i)
				}
				if data[i] != want {
					return nil, 0
				}
			}
			if neg {
				value = -value
			}
			rows[j][col] = value
			i++
		}
		i = skip(data, i)
	}
	if data[i] != ']' {
		return nil, 0
	}
	return rows, i + 1
}

// Read returns tables in names order. The expected names are distinct
// nonempty ASCII identifiers. No output retains the input bytes.
func Read(data []byte, names []string) ([][][4]int64, bool) {
	if len(data) > inputLimit || len(names) < 1 || len(names) > 5 {
		return nil, false
	}
	end := len(data)
	for end > 0 && white(data[end-1]) {
		end--
	}
	if end < 8 || data[end-1] != '}' {
		return nil, false
	}
	data = data[:end:end]
	i := skip(data, 0)
	if data[i] != '{' {
		return nil, false
	}
	i++
	tables := make([][][4]int64, len(names))
	for j := range names {
		i = skip(data, i)
		if j != 0 {
			if data[i] != ',' {
				return nil, false
			}
			i = skip(data, i+1)
		}
		if data[i] != '"' {
			return nil, false
		}
		i++
		// An escaped quote cannot occur in a matching identifier. A
		// backslash directly before this quote fails the key check.
		length := bytes.IndexByte(data[i:], '"')
		if length < 1 {
			return nil, false
		}
		k := keyIndex(data[i:i+length], names)
		if k < 0 || tables[k] != nil {
			return nil, false
		}
		i = skip(data, i+length+1)
		if data[i] != ':' {
			return nil, false
		}
		i = skip(data, i+1)
		if data[i] != '[' {
			return nil, false
		}
		rows, next := table(data, i+1, j+1 == len(names))
		if rows == nil {
			return nil, false
		}
		tables[k] = rows
		i = next
	}
	if skip(data, i) != len(data)-1 {
		return nil, false
	}
	return tables, true
}
