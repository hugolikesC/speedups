package main

func spaceG(b byte) bool {
	return b == ' ' || b == '\n' || b == '\r' || b == '\t'
}

func trimG(s []byte) []byte {
	for len(s) > 0 && spaceG(s[0]) {
		s = s[1:]
	}
	for len(s) > 0 && spaceG(s[len(s)-1]) {
		s = s[:len(s)-1]
	}
	return s
}

func wordG(s []byte) uint64 {
	_ = s[7]
	return uint64(s[0]) | uint64(s[1])<<8 | uint64(s[2])<<16 | uint64(s[3])<<24 |
		uint64(s[4])<<32 | uint64(s[5])<<40 | uint64(s[6])<<48 | uint64(s[7])<<56
}

// Check eight bytes together without interpreting strings or nested values.
// A high bit rejects non-ASCII. With all bytes below 128, adding one to
// each byte cannot carry and sets a high bit exactly where DEL occurred.
func asciiG(s []byte) bool {
	for len(s) >= 8 {
		w := wordG(s)
		if (w|(w+0x0101010101010101))&0x8080808080808080 != 0 {
			return false
		}
		s = s[8:]
	}
	for _, b := range s {
		if b >= 127 {
			return false
		}
	}
	return true
}

// splitG consumes exactly the first two fields and the outer brackets.
// The caller must validate the entire returned slice as one JSON value.
func splitG(line []byte) (string, string, []byte, bool) {
	line = trimG(line)
	n := len(line)
	if n < 14 || line[0] != '[' || line[1] != '"' || line[n-1] != ']' {
		return "", "", nil, false
	}
	var cmd string
	var wantText bool
	switch {
	case string(line[2:7]) == `sum",`:
		cmd, wantText = "sum", true
	case string(line[2:10]) == `ranges",`:
		cmd, wantText = "ranges", true
	case string(line[2:8]) == `walk",`:
		cmd = "walk"
	case string(line[2:8]) == `step",`:
		cmd = "step"
	case string(line[2:9]) == `curve",`:
		cmd = "curve"
	case string(line[2:11]) == `rounded",`:
		cmd = "rounded"
	default:
		return "", "", nil, false
	}

	i := 4 + len(cmd)
	if line[i] == ' ' {
		i++
	}
	if line[i] != '"' {
		return "", "", nil, false
	}
	start := i + 1
	i = start
	if wantText {
		// Subtracting space flags controls. XOR makes a quote or backslash
		// zero, so subtracting one flags it. Locate the first flag below.
		const ones uint64 = 0x0101010101010101
		for i <= n-8 {
			w := wordG(line[i:])
			flags := w | (w + ones) | (w - ' '*ones) | ((w ^ '"'*ones) - ones) | ((w ^ '\\'*ones) - ones)
			if flags&0x8080808080808080 != 0 {
				break
			}
			i += 8
		}
		for i <= n-5 && line[i] != '"' {
			b := line[i]
			if b < ' ' || b > '~' || b == '\\' {
				return "", "", nil, false
			}
			i++
		}
		if i == start {
			return "", "", nil, false
		}
	}
	// The closing quote, comma, empty container and outer ] need five bytes.
	if i > n-5 || line[i] != '"' || line[i+1] != ',' {
		return "", "", nil, false
	}
	data := trimG(line[i+2 : n-1])
	if len(data) < 2 {
		return "", "", nil, false
	}
	first, last := data[0], data[len(data)-1]
	if !((first == '[' && last == ']') || (first == '{' && last == '}')) || !asciiG(data) {
		return "", "", nil, false
	}
	return cmd, string(line[start:i]), data[:len(data):len(data)], true
}
