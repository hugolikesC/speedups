// speedindex prints the complete heading index of a trusted, unchanged UTF-8 vault.
// Relative names must already be NFC. Only the standard library is needed.
package main

import (
	"archive/zip"
	"bytes"
	"errors"
	"io"
	"io/fs"
	"os"
	"path/filepath"
	"slices"
	"strings"
	"syscall"
	"unicode/utf8"
)

const (
	maxEntries = 16384
	maxDepth   = 64
	maxName    = 4096
	maxArchive = 32 << 20
	maxPage    = 4 << 20
	maxText    = 64 << 20
	maxIndex   = 32 << 20
	prefix     = "Speedups Galaxy/"
	home       = "Start Here.md"
)

var (
	errLimit = errors.New("vault exceeds a size or count limit")
	errPath  = errors.New("invalid name, link or file type")
	errUsage = errors.New("usage: speedindex Folder|Zip|Home PATH")
)

// Python json.dumps(ensure_ascii=False) leaves HTML, DEL and U+2028/U+2029
// untouched. Copy each unescaped UTF-8 span as one block.
func quote(out, text []byte) []byte {
	const digits = "0123456789abcdef"
	out = append(out, '"')
	start := 0
	for i, c := range text {
		if c >= ' ' && c != '"' && c != '\\' {
			continue
		}
		out = append(out, text[start:i]...)
		out = append(out, '\\')
		switch c {
		case '"', '\\':
			out = append(out, c)
		case '\b':
			out = append(out, 'b')
		case '\f':
			out = append(out, 'f')
		case '\n':
			out = append(out, 'n')
		case '\r':
			out = append(out, 'r')
		case '\t':
			out = append(out, 't')
		default:
			out = append(out, 'u', '0', '0', digits[c>>4], digits[c&15])
		}
		start = i + 1
	}
	out = append(out, text[start:]...)
	return append(out, '"')
}

func horizontal(c byte) bool { return c == ' ' || c == '\t' }

// Every delimiter is ASCII. A byte search on validated UTF-8 always stops at
// a code point boundary. Only LF ends a line, including inside a fence.
func headings(out, page []byte) []byte {
	out = append(out, '[')
	first := len(out)
	var fence byte
	width := 0
	for len(page) != 0 {
		line := page
		if end := bytes.IndexByte(page, '\n'); end >= 0 {
			line, page = page[:end], page[end+1:]
		} else {
			page = nil
		}
		for i := 0; i < 3 && len(line) > 0 && line[0] == ' '; i++ {
			line = line[1:]
		}
		if len(line) == 0 {
			continue
		}
		mark := line[0]
		if fence != 0 && mark != fence {
			continue
		}
		if mark != '#' && mark != '`' && mark != '~' {
			continue
		}
		n := 1
		for n < len(line) && line[n] == mark {
			n++
		}
		rest := line[n:]
		if mark != '#' {
			if fence == 0 && n >= 3 {
				fence, width = mark, n
			} else if fence != 0 && n >= width && len(bytes.Trim(rest, " \t")) == 0 {
				fence = 0
			}
			continue
		}
		if n > 6 || len(rest) > 0 && !horizontal(rest[0]) {
			continue
		}
		title := bytes.Trim(rest, " \t")
		cut := len(title)
		for cut > 0 && title[cut-1] == '#' {
			cut--
		}
		if cut < len(title) && (cut == 0 || horizontal(title[cut-1])) {
			title = bytes.TrimRight(title[:cut], " \t")
		}
		if len(out) != first {
			out = append(out, ',')
		}
		out = append(out, '[', '0'+byte(n), ',')
		out = quote(out, title)
		out = append(out, ']')
	}
	return append(out, ']')
}

type page struct {
	name   string
	member *zip.File // nil for files in a directory
}

// Trusted local POSIX files only. Reject hard links as well as symbolic links.
func regular(info fs.FileInfo) bool {
	stat, ok := info.Sys().(*syscall.Stat_t)
	return info.Mode().IsRegular() && ok && stat.Nlink == 1
}

func folderPages(root string) ([]page, error) {
	var pages []page
	count := 0
	var walk func(string, int) error
	walk = func(rel string, depth int) error {
		dir, err := os.Open(root + "/" + rel)
		if err != nil {
			return err
		}
		defer dir.Close()
		for {
			entries, err := dir.ReadDir(128)
			if err == io.EOF {
				return nil
			}
			if err != nil {
				return err
			}
			for _, e := range entries {
				count++
				name := rel + e.Name()
				if count > maxEntries || len(name) > maxName || depth > maxDepth {
					return errLimit
				}
				if !utf8.ValidString(e.Name()) {
					return errPath
				}
				switch e.Type() {
				case fs.ModeDir:
					if err := walk(name+"/", depth+1); err != nil {
						return err
					}
				case 0:
					info, err := e.Info()
					if err != nil {
						return err
					}
					if !regular(info) {
						return errPath
					}
					if strings.HasSuffix(name, ".md") {
						if info.Size() > maxPage {
							return errLimit
						}
						pages = append(pages, page{name, nil})
					}
				default:
					return errPath
				}
			}
		}
	}
	err := walk("", 1)
	return pages, err
}

func zipPages(files []*zip.File) ([]page, error) {
	if len(files) > maxEntries {
		return nil, errLimit
	}
	seen := make(map[string]bool, len(files)) // true for a directory
	var pages []page
	for _, f := range files {
		name := strings.TrimSuffix(f.Name, "/")
		if len(name) > maxName || strings.Count(name, "/") >= maxDepth {
			return nil, errLimit
		}
		if name == "." || !fs.ValidPath(name) || strings.ContainsAny(name, "\\:\x00") ||
			f.NonUTF8 || f.Flags&1 != 0 {
			return nil, errPath
		}
		kind := f.Mode().Type()
		if kind != 0 && kind != fs.ModeDir || (kind == fs.ModeDir) != (name != f.Name) {
			return nil, errPath
		}
		if _, ok := seen[name]; ok {
			return nil, errors.New("duplicate ZIP name")
		}
		seen[name] = kind == fs.ModeDir
		if kind == 0 && strings.HasPrefix(name, prefix) && strings.HasSuffix(name, ".md") {
			if f.UncompressedSize64 > maxPage {
				return nil, errLimit
			}
			pages = append(pages, page{name[len(prefix):], f})
		}
	}
	for name := range seen {
		for i := 0; i < len(name); i++ {
			if name[i] == '/' {
				if dir, ok := seen[name[:i]]; ok && !dir {
					return nil, errPath
				}
			}
		}
	}
	return pages, nil
}

func (p page) read(root string, buf *bytes.Buffer) error {
	var in io.ReadCloser
	var err error
	if p.member != nil {
		in, err = p.member.Open()
	} else {
		in, err = os.Open(root + "/" + p.name)
	}
	if err != nil {
		return err
	}
	buf.Reset()
	_, err = buf.ReadFrom(io.LimitReader(in, maxPage+1))
	closeErr := in.Close()
	if err != nil {
		return err
	}
	if buf.Len() > maxPage {
		return errLimit
	}
	if !utf8.Valid(buf.Bytes()) {
		return errors.New("invalid UTF-8 in Markdown")
	}
	return closeErr
}

func index(task, source string) ([]byte, error) {
	if source == "" {
		return nil, errUsage
	}
	root := filepath.Clean(source)
	info, err := os.Lstat(root)
	if err != nil {
		return nil, err
	}
	var pages []page
	switch task {
	case "Zip":
		if !regular(info) {
			return nil, errPath
		}
		if info.Size() > maxArchive {
			return nil, errLimit
		}
		archive, err := zip.OpenReader(root)
		if archive != nil {
			defer archive.Close()
		}
		if err != nil {
			return nil, err
		}
		pages, err = zipPages(archive.File)
		if err != nil {
			return nil, err
		}
	case "Folder":
		if !info.IsDir() {
			return nil, errPath
		}
		pages, err = folderPages(root)
		if err != nil {
			return nil, err
		}
	case "Home":
		if !info.IsDir() {
			return nil, errPath
		}
		start, err := os.Lstat(root + "/" + home)
		if err != nil {
			return nil, err
		}
		if !regular(start) {
			return nil, errPath
		}
		pages = []page{{home, nil}}
	default:
		return nil, errUsage
	}
	slices.SortFunc(pages, func(a, b page) int { return strings.Compare(a.name, b.name) })
	var buf bytes.Buffer
	total := 0
	out := append(make([]byte, 0, 256*len(pages)+3), '[')
	for i, p := range pages {
		if err := p.read(root, &buf); err != nil {
			return nil, err
		}
		total += buf.Len()
		if total > maxText {
			return nil, errLimit
		}
		if i > 0 {
			out = append(out, ',')
		}
		out = append(out, '[')
		out = quote(out, []byte(p.name))
		out = append(out, ',')
		out = headings(out, buf.Bytes())
		out = append(out, ']')
		if len(out) > maxIndex-2 {
			return nil, errLimit
		}
	}
	return append(out, ']', '\n'), nil
}

func run(args []string, stdout io.Writer) error {
	if len(args) != 2 {
		return errUsage
	}
	answer, err := index(args[0], args[1])
	if err != nil {
		return err
	}
	n, err := stdout.Write(answer)
	if n != len(answer) && err == nil {
		return io.ErrShortWrite
	}
	return err
}

func main() {
	if err := run(os.Args[1:], os.Stdout); err != nil {
		os.Stderr.WriteString("speedindex: " + err.Error() + "\n")
		os.Exit(1)
	}
}
