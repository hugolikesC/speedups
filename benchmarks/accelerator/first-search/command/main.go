// Command speedfind answers a batch of literal substring queries over local files.
package main

import (
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"math/bits"
	"os"
	"strings"
	"unicode/utf8"
)

const usage = `speedfind 1.0.0
Usage: speedfind [--labels] [--] TERMS FILE [FILE ...]

Search trusted regular files for exact byte strings, one per nonempty line
of TERMS. Match case and whitespace. LF and CRLF are line separators.
Print JSON with one row for each input file in order. Each row lists the
one-based line numbers of terms present, keeping duplicate queries.
With --labels, print file names and matching terms instead (UTF-8 only).
No saved index is created. Use -- before a terms file beginning with "-".
`

const (
	maxWords    = 4096
	maxWord     = 1024
	wordBudget  = 256 << 10
	maxFiles    = 16384
	maxFile     = 16 << 20
	dataBudget  = 128 << 20
	labelBudget = 32 << 20
)

func readFile(name string, limit int) ([]byte, error) {
	// Reject special files, including named pipes, before opening.
	info, err := os.Stat(name)
	if err != nil {
		return nil, err
	}
	if !info.Mode().IsRegular() || info.Size() > int64(limit) {
		return nil, fmt.Errorf("%q is not a regular file within the remaining byte limit", name)
	}
	f, err := os.Open(name)
	if err != nil {
		return nil, err
	}
	defer f.Close()
	current, err := f.Stat()
	if err != nil {
		return nil, err
	}
	if !current.Mode().IsRegular() || !os.SameFile(info, current) || current.Size() != info.Size() {
		return nil, fmt.Errorf("file changed while opening %q", name)
	}
	data := make([]byte, int(info.Size())+1)
	n, err := io.ReadFull(f, data)
	if err != nil && !errors.Is(err, io.ErrUnexpectedEOF) && !errors.Is(err, io.EOF) {
		return nil, err
	}
	if n != len(data)-1 {
		return nil, fmt.Errorf("file size changed while reading %q", name)
	}
	return data[:n:n], nil
}

func terms(data []byte, labels bool) ([][]byte, error) {
	if len(data) == 0 {
		return nil, errors.New("empty terms file")
	}
	result := make([][]byte, 0, min(bytes.Count(data, []byte{'\n'})+1, maxWords))
	budget := wordBudget
	for len(data) > 0 {
		word, rest, lf := bytes.Cut(data, []byte{'\n'})
		if lf {
			word = bytes.TrimSuffix(word, []byte{'\r'})
		}
		if len(word) == 0 || len(word) > maxWord {
			return nil, fmt.Errorf("line %d must contain 1 to %d bytes", len(result)+1, maxWord)
		}
		if len(result) == maxWords || len(word) > budget {
			return nil, errors.New("too many terms or term bytes")
		}
		if labels && !utf8.Valid(word) {
			return nil, fmt.Errorf("line %d is not UTF-8", len(result)+1)
		}
		result = append(result, word)
		budget -= len(word)
		data = rest
	}
	return result, nil
}

type labelledRow struct {
	File  string   `json:"file"`
	Terms []string `json:"terms"`
}

func output(w io.Writer, paths []string, words [][]byte, matches []uint64, labels bool) error {
	stride := (len(words) + 63) / 64
	if len(matches) != len(paths)*stride {
		return errors.New("unexpected match matrix")
	}
	var out any
	rows := make([][]int, len(paths))
	var named []labelledRow
	if labels {
		named = make([]labelledRow, len(paths))
	}
	// Bound requested label material before serialising even on dense output.
	left := labelBudget
	for i, name := range paths {
		rows[i] = []int{}
		if labels {
			left -= len(name)
			if left < 0 {
				return errors.New("label output too large, omit --labels")
			}
			named[i] = labelledRow{File: name, Terms: []string{}}
		}
		for j, b := range matches[i*stride : (i+1)*stride] {
			for b != 0 {
				k := j*64 + bits.TrailingZeros64(b)
				if k >= len(words) {
					return errors.New("invalid result padding")
				}
				if labels {
					left -= len(words[k]) + 8
					if left < 0 {
						return errors.New("label output too large, omit --labels")
					}
					named[i].Terms = append(named[i].Terms, string(words[k]))
				} else {
					rows[i] = append(rows[i], k+1)
				}
				b &= b - 1
			}
		}
	}
	if labels {
		out = named
	} else {
		out = rows
	}
	enc := json.NewEncoder(w)
	enc.SetEscapeHTML(false)
	return enc.Encode(out)
}

func run(args []string, w io.Writer) error {
	if len(args) == 1 && (args[0] == "-h" || args[0] == "--help") {
		_, err := io.WriteString(w, usage)
		return err
	}
	if len(args) == 1 && args[0] == "--version" {
		_, err := io.WriteString(w, "speedfind 1.0.0\n")
		return err
	}
	labels := len(args) > 0 && args[0] == "--labels"
	if labels {
		args = args[1:]
	}
	if len(args) > 0 && args[0] == "--" {
		args = args[1:]
	} else if len(args) > 0 && strings.HasPrefix(args[0], "-") {
		return errors.New("unknown option, use --help")
	}
	if len(args) < 2 || len(args)-1 > maxFiles {
		return errors.New("supply one terms file and 1 to 16384 files, see --help")
	}
	data, err := readFile(args[0], wordBudget+maxWords*2)
	if err != nil {
		return err
	}
	words, err := terms(data, labels)
	if err != nil {
		return err
	}
	paths := args[1:]
	files := make([][]byte, len(paths))
	left := dataBudget
	for i, name := range paths {
		if labels && !utf8.ValidString(name) {
			return errors.New("file path is not UTF-8")
		}
		f, err := readFile(name, min(maxFile, left))
		if err != nil {
			return err
		}
		files[i] = f
		left -= len(f)
	}
	return output(w, paths, words, matchBY(files, words), labels)
}

func main() {
	if err := run(os.Args[1:], os.Stdout); err != nil {
		fmt.Fprintln(os.Stderr, "speedfind:", err)
		os.Exit(2)
	}
}
