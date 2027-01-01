package main

func spaceBD(b byte) bool {
	return b == ' ' || b == '\n' || b == '\r' || b == '\t'
}

func trimBD(s []byte) []byte {
	for len(s) > 0 && spaceBD(s[0]) {
		s = s[1:]
	}
	for len(s) > 0 && spaceBD(s[len(s)-1]) {
		s = s[:len(s)-1]
	}
	return s[:len(s):len(s)]
}

// Reject DEL and non-ASCII without decoding the payload. If every byte
// is below 127, adding one per byte sets no high bit and has no carry.
// Any byte above 127 already has its high bit set in the original word.
func asciiBD(s []byte) bool {
	for len(s) >= 8 {
		w := uint64(s[0]) | uint64(s[1])<<8 | uint64(s[2])<<16 | uint64(s[3])<<24 |
			uint64(s[4])<<32 | uint64(s[5])<<40 | uint64(s[6])<<48 | uint64(s[7])<<56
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

func splitBD(line []byte) (string, string, []byte, bool) {
	line = trimBD(line)
	// The shortest supported request has 14 bytes. A command occupies
	// three through seven bytes, so its closing quote is at index 5..9.
	if len(line) < 14 || line[0] != '[' || line[1] != '"' || line[len(line)-1] != ']' {
		return "", "", nil, false
	}
	i := 5
	for i < 10 && line[i] != '"' {
		i++
	}
	if i == 10 || line[i+1] != ',' {
		return "", "", nil, false
	}
	var command string
	var needsText bool
	switch string(line[2:i]) {
	case "sum":
		command, needsText = "sum", true
	case "ranges":
		command, needsText = "ranges", true
	case "walk":
		command = "walk"
	case "step":
		command = "step"
	case "curve":
		command = "curve"
	case "rounded":
		command = "rounded"
	default:
		return "", "", nil, false
	}

	end := len(line) - 1
	i += 2
	for i < end && spaceBD(line[i]) {
		i++
	}
	if line[i] != '"' {
		return "", "", nil, false
	}
	i++
	start := i
	for i < end && line[i] != '"' {
		if b := line[i]; b < 32 || b >= 127 || b == '\\' {
			return "", "", nil, false
		}
		i++
	}
	if i+1 >= end || line[i+1] != ',' || (i > start) != needsText {
		return "", "", nil, false
	}

	// The solver checks that this entire slice is exactly one value.
	data := trimBD(line[i+2 : end])
	if len(data) < 2 {
		return "", "", nil, false
	}
	first, last := data[0], data[len(data)-1]
	if !((first == '[' && last == ']') || (first == '{' && last == '}')) || !asciiBD(data) {
		return "", "", nil, false
	}
	return command, string(line[start:i]), data, true
}
