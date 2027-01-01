package main

// Check for literal DEL and high bytes without decoding the payload.
// If all high bits are clear, adding one per byte cannot carry between
// bytes and sets exactly the high bits corresponding to DEL.
func asciiCI(data []byte) bool {
	for len(data) >= 8 {
		w := uint64(data[0]) | uint64(data[1])<<8 | uint64(data[2])<<16 | uint64(data[3])<<24 |
			uint64(data[4])<<32 | uint64(data[5])<<40 | uint64(data[6])<<48 | uint64(data[7])<<56
		if (w|(w+0x0101010101010101))&0x8080808080808080 != 0 {
			return false
		}
		data = data[8:]
	}
	for _, c := range data {
		if c >= 127 {
			return false
		}
	}
	return true
}

func splitCI(line []byte) (string, string, []byte, bool) {
	// The shortest supported requests have 14 bytes, including the
	// two delimiters of the data. All six literal prefixes fit.
	n := len(line)
	if n < 14 || line[n-1] != ']' {
		return "", "", nil, false
	}
	var cmd string
	switch {
	case string(line[:7]) == `["sum",`:
		cmd = "sum"
	case string(line[:10]) == `["ranges",`:
		cmd = "ranges"
	case string(line[:8]) == `["walk",`:
		cmd = "walk"
	case string(line[:8]) == `["step",`:
		cmd = "step"
	case string(line[:9]) == `["curve",`:
		cmd = "curve"
	case string(line[:11]) == `["rounded",`:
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
	start := i + 1
	end := start
	// Leave room for a closing quote, comma, array or object, and ].
	for end <= n-5 && line[end] != '"' {
		c := line[end]
		if c < ' ' || c > '~' || c == '\\' {
			return "", "", nil, false
		}
		end++
	}
	needsExpression := cmd == "sum" || cmd == "ranges"
	if end > n-5 || line[end+1] != ',' || (end > start) != needsExpression {
		return "", "", nil, false
	}

	i = end + 2
	if line[i] == ' ' {
		i++
	}
	// The solver checks for exactly one complete value. Punctuation
	// inside the data therefore never participates in splitting it.
	array := line[i] == '[' && line[n-2] == ']'
	object := line[i] == '{' && line[n-2] == '}'
	data := line[i : n-1 : n-1]
	if !(array || object) || !asciiCI(data) {
		return "", "", nil, false
	}
	return cmd, string(line[start:end]), data, true
}
