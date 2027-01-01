package main

func loadEightR(data []byte) uint64 {
	_ = data[7]
	return uint64(data[0]) | uint64(data[1])<<8 | uint64(data[2])<<16 |
		uint64(data[3])<<24 | uint64(data[4])<<32 | uint64(data[5])<<40 |
		uint64(data[6])<<48 | uint64(data[7])<<56
}

// Screen literal bytes without interpreting any string or nesting in data.
// If all bytes are below 127, adding one to each cannot carry between
// bytes. A 127 sets a high bit on addition. Larger bytes already have one.
func asciiR(data []byte) bool {
	for len(data) >= 8 {
		word := loadEightR(data)
		if (word|(word+0x0101010101010101))&0x8080808080808080 != 0 {
			return false
		}
		data = data[8:]
	}
	for _, b := range data {
		if b >= 127 {
			return false
		}
	}
	return true
}

// The downstream decoder must check for exactly one complete JSON value
// in the subslice. Its end check rejects extra fields or trailing tokens.
func splitR(line []byte) (string, string, []byte, bool) {
	// The shortest accepted request is 14 bytes. The longest prefix
	// through its first comma is 11, leaving room for a space and quote.
	if len(line) < 14 || line[len(line)-1] != ']' {
		return "", "", nil, false
	}
	var prefix string
	needsText := false
	switch line[2] {
	case 's':
		if line[3] == 'u' {
			prefix, needsText = `["sum",`, true
		} else {
			prefix = `["step",`
		}
	case 'r':
		if line[3] == 'a' {
			prefix, needsText = `["ranges",`, true
		} else {
			prefix = `["rounded",`
		}
	case 'w':
		prefix = `["walk",`
	case 'c':
		prefix = `["curve",`
	default:
		return "", "", nil, false
	}
	i := len(prefix)
	if string(line[:i]) != prefix {
		return "", "", nil, false
	}
	if line[i] == ' ' {
		i++
	}
	if line[i] != '"' {
		return "", "", nil, false
	}
	start := i + 1
	i = start
	if needsText {
		for i < len(line) && line[i] == ' ' {
			i++
		}
		if i == len(line) || line[i] == '"' {
			return "", "", nil, false
		}
		// Skip plain groups of eight. Subtracting 32 flags a control.
		// XOR maps a quote or backslash to zero, so subtracting one
		// flags its first occurrence. Any borrow already implies a hit.
		const ones = 0x0101010101010101
		for len(line)-i >= 8 {
			w := loadEightR(line[i:])
			quote, escape := w^('"'*ones), w^('\\'*ones)
			if (w|(w+ones)|(w-32*ones)|(quote-ones)|(escape-ones))&(128*ones) != 0 {
				break
			}
			i += 8
		}
		for i < len(line) && line[i] != '"' {
			b := line[i]
			if b < ' ' || b >= 127 || b == '\\' {
				return "", "", nil, false
			}
			i++
		}
	}
	// Require a closing quote, comma, at least two data bytes and final ].
	if len(line)-i < 5 || line[i] != '"' || line[i+1] != ',' {
		return "", "", nil, false
	}
	j := i + 2
	if line[j] == ' ' {
		j++
	}
	end := len(line) - 1
	raw := line[j:end:end]
	if len(raw) < 2 || !(raw[0] == '[' && raw[len(raw)-1] == ']' ||
		raw[0] == '{' && raw[len(raw)-1] == '}') || !asciiR(raw[1:len(raw)-1]) {
		return "", "", nil, false
	}
	return prefix[2 : len(prefix)-2], string(line[start:i]), raw, true
}
