package main

// The shortest supported request has 14 bytes. Literal prefixes verify
// every command byte and both delimiters without allocating a string.
func splitBY(line []byte) (string, string, []byte, bool) {
	end := len(line) - 1
	if end < 13 || line[end] != ']' {
		return "", "", nil, false
	}
	var command string
	needsText := false
	switch {
	case string(line[:7]) == `["sum",`:
		command, needsText = "sum", true
	case string(line[:10]) == `["ranges",`:
		command, needsText = "ranges", true
	case string(line[:8]) == `["walk",`:
		command = "walk"
	case string(line[:8]) == `["step",`:
		command = "step"
	case string(line[:9]) == `["curve",`:
		command = "curve"
	case string(line[:11]) == `["rounded",`:
		command = "rounded"
	default:
		return "", "", nil, false
	}

	first := len(command) + 4
	if line[first] == ' ' {
		first++
	}
	if line[first] != '"' {
		return "", "", nil, false
	}
	first++
	stop := first
	if needsText {
		for stop < end && line[stop] != '"' {
			if c := line[stop]; c < ' ' || c > '~' || c == '\\' {
				return "", "", nil, false
			}
			stop++
		}
		if stop == first {
			return "", "", nil, false
		}
	}
	// Leave room for the closing quote, comma and two data delimiters.
	if stop > end-4 || line[stop] != '"' || line[stop+1] != ',' {
		return "", "", nil, false
	}
	start := stop + 2
	if line[start] == ' ' {
		start++
	}
	opener, closer := line[start], line[end-1]
	if !(opener == '[' && closer == ']' || opener == '{' && closer == '}') {
		return "", "", nil, false
	}

	// The solver checks for one complete value, including trailing tokens.
	// Exclude the outer bracket from both the length and the capacity.
	if !printableBY(line[start+1 : end-1]) {
		return "", "", nil, false
	}
	return command, string(line[first:stop]), line[start:end:end], true
}

// Check compact data for literal controls, DEL and high bytes without
// decoding strings. The original high bit catches any byte
// above ASCII. In ASCII, adding one flags DEL and subtracting
// space flags a control byte, including the first byte causing a borrow.
func printableBY(b []byte) bool {
	for len(b) >= 8 {
		w := uint64(b[0]) | uint64(b[1])<<8 | uint64(b[2])<<16 | uint64(b[3])<<24 |
			uint64(b[4])<<32 | uint64(b[5])<<40 | uint64(b[6])<<48 | uint64(b[7])<<56
		if (w|(w+0x0101010101010101)|(w-0x2020202020202020))&0x8080808080808080 != 0 {
			return false
		}
		b = b[8:]
	}
	for _, c := range b {
		if c < ' ' || c > '~' {
			return false
		}
	}
	return true
}
