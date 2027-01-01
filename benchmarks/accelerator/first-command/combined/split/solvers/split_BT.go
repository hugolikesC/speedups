package main

func spaceBT(c byte) bool {
	return c == ' ' || c == '\t' || c == '\r' || c == '\n'
}

func trimBT(s []byte) []byte {
	for len(s) > 0 && spaceBT(s[0]) {
		s = s[1:]
	}
	for len(s) > 0 && spaceBT(s[len(s)-1]) {
		s = s[:len(s)-1]
	}
	return s
}

// Exclude DEL and non-ASCII even inside data strings. No JSON decoding is
// needed here. If every byte is below 127, adding one per byte cannot carry
// or set a high bit. Otherwise a high bit is set before or after addition.
func asciiBT(s []byte) bool {
	for len(s) >= 8 {
		word := uint64(s[0]) | uint64(s[1])<<8 | uint64(s[2])<<16 | uint64(s[3])<<24 |
			uint64(s[4])<<32 | uint64(s[5])<<40 | uint64(s[6])<<48 | uint64(s[7])<<56
		if (word|(word+0x0101010101010101))&0x8080808080808080 != 0 {
			return false
		}
		s = s[8:]
	}
	for _, c := range s {
		if c >= 127 {
			return false
		}
	}
	return true
}

func splitBT(line []byte) (string, string, []byte, bool) {
	line = trimBT(line)
	// Even ["sum","x",[]] takes 14 bytes. Match the first comma too,
	// so a longer spelling cannot be mistaken for a command.
	if len(line) < 14 || line[len(line)-1] != ']' {
		return "", "", nil, false
	}
	var cmd string
	var needsText bool
	switch {
	case string(line[:7]) == `["sum",`:
		cmd, needsText = "sum", true
	case string(line[:10]) == `["ranges",`:
		cmd, needsText = "ranges", true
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

	// The shortest remainder is "",[] once the outer bracket is removed.
	rest := trimBT(line[len(cmd)+4 : len(line)-1])
	if len(rest) < 5 || rest[0] != '"' {
		return "", "", nil, false
	}
	end := 1
	if needsText {
		for end <= len(rest)-4 && rest[end] != '"' {
			c := rest[end]
			if c < 32 || c >= 127 || c == '\\' {
				return "", "", nil, false
			}
			end++
		}
		if end == 1 {
			return "", "", nil, false
		}
	}
	if end > len(rest)-4 || rest[end] != '"' || rest[end+1] != ',' {
		return "", "", nil, false
	}

	// The solver must consume exactly one JSON value, including any nested
	// strings and delimiters. Leave that parsing to it and share the bytes.
	raw := trimBT(rest[end+2:])
	if len(raw) < 2 {
		return "", "", nil, false
	}
	last := raw[len(raw)-1]
	if (raw[0] != '[' || last != ']') && (raw[0] != '{' || last != '}') {
		return "", "", nil, false
	}
	if !asciiBT(raw) {
		return "", "", nil, false
	}
	// Limit capacity so appending to the payload cannot overwrite the envelope.
	return cmd, string(rest[1:end]), raw[:len(raw):len(raw)], true
}
