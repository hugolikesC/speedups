package main

func spaceBH(b byte) bool {
	return b == ' ' || b == '\t' || b == '\r' || b == '\n'
}

func trimBH(b []byte) []byte {
	for len(b) != 0 && spaceBH(b[0]) {
		b = b[1:]
	}
	for len(b) != 0 && spaceBH(b[len(b)-1]) {
		b = b[:len(b)-1]
	}
	return b
}

// Reject raw DEL and high bytes without parsing the payload. With all
// original high bits clear, adding one per byte cannot carry across bytes.
func asciiBH(b []byte) bool {
	for len(b) >= 8 {
		word := uint64(b[0]) | uint64(b[1])<<8 | uint64(b[2])<<16 | uint64(b[3])<<24 |
			uint64(b[4])<<32 | uint64(b[5])<<40 | uint64(b[6])<<48 | uint64(b[7])<<56
		if (word|(word+0x0101010101010101))&0x8080808080808080 != 0 {
			return false
		}
		b = b[8:]
	}
	for _, c := range b {
		if c >= 127 {
			return false
		}
	}
	return true
}

func splitBH(line []byte) (string, string, []byte, bool) {
	line = trimBH(line)
	// Even the shortest supported request has fourteen bytes.
	if len(line) < 14 || line[0] != '[' || line[1] != '"' || line[len(line)-1] != ']' {
		return "", "", nil, false
	}
	var cmd string
	switch {
	case string(line[2:7]) == `sum",`:
		cmd = "sum"
	case string(line[2:10]) == `ranges",`:
		cmd = "ranges"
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

	i := len(cmd) + 4
	if line[i] == ' ' {
		i++
	}
	if line[i] != '"' {
		return "", "", nil, false
	}
	i++
	start := i
	if cmd == "sum" || cmd == "ranges" {
		for i < len(line) && line[i] != '"' {
			if line[i] < 32 || line[i] >= 127 || line[i] == '\\' {
				return "", "", nil, false
			}
			i++
		}
		if i == start {
			return "", "", nil, false
		}
	}
	if i > len(line)-5 || line[i] != '"' || line[i+1] != ',' {
		return "", "", nil, false
	}
	// Remove only the outer bracket. The solver checks that the remainder
	// is exactly one complete value, including all internal punctuation.
	data := trimBH(line[i+2 : len(line)-1])
	if len(data) < 2 {
		return "", "", nil, false
	}
	last := data[len(data)-1]
	if !(data[0] == '[' && last == ']' || data[0] == '{' && last == '}') || !asciiBH(data) {
		return "", "", nil, false
	}
	return cmd, string(line[start:i]), data[:len(data):len(data)], true
}
