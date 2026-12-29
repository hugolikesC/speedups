package main

import (
	"archive/zip"
	"bytes"
	"io"
	"os"
	"strings"
	"syscall"
	"testing"
)

func TestHeadings(t *testing.T) {
	cases := []struct{ input, want string }{
		{"", "[]"},
		{"#\n###\t###\n###### last", `[[1,""],[3,""],[6,"last"]]`},
		{"#x\n####### no\n   ## yes\n    # ignored\n\t# ignored", `[[2,"yes"]]`},
		{"# x###\n# x#\t##\t\n#\t # x\t \n# y ###\r\n", `[[1,"x###"],[1,"x#"],[1,"# x"],[1,"y ###\r"]]`},
		{"# A\n   ~~~~lang\n# hidden\n~~~\n# hidden\n~~~~x\n# hidden\n~~~~~ \t\n## B", `[[1,"A"],[2,"B"]]`},
		{"\x60\x60\x60\n~~~\n# hidden\n\x60\x60\x60\r\n# hidden\n \x60\x60\x60\n# kept", `[[1,"kept"]]`},
		{"# <&>é\u2028🌍\u2029Ω\u00a0\t\n# \x00\x0f\b\f\r\t\"\\", "[[1,\"<&>é\u2028🌍\u2029Ω\u00a0\"],[1,\"\\u0000\\u000f\\b\\f\\r\\t\\\"\\\\\"]]"},
		{"#\r\n# \r\n##\u2003no\n#\t##\t#", `[[1,"\r"],[1,"##"]]`},
		{strings.Repeat("#", 1<<16) + "\n# after", `[[1,"after"]]`},
	}
	for i, c := range cases {
		if got := string(headings(nil, []byte(c.input))); got != c.want {
			t.Errorf("case %d got %q, want %q", i, got, c.want)
		}
	}
}

func must(t *testing.T, err error) {
	t.Helper()
	if err != nil {
		t.Fatal(err)
	}
}

// An empty expected string means the operation must fail before any writes.
func check(t *testing.T, want string, args ...string) {
	t.Helper()
	var output bytes.Buffer
	err := run(args, &output)
	if (err != nil) != (want == "") || output.String() != want {
		t.Fatalf("%q returned %v and %q, want %q", args, err, output.String(), want)
	}
}

type shortWriter struct{}

func (shortWriter) Write(data []byte) (int, error) { return 0, nil }

func TestCommand(t *testing.T) {
	root := t.TempDir()
	check(t, "")
	check(t, "", "Folder")
	check(t, "", "Folder", root, "extra")
	check(t, "", "unknown", root)
	check(t, "", "Home", root)
	check(t, "", "Zip", root)
	check(t, "[]\n", "Folder", root)
	must(t, os.Mkdir(root+"/A", 0700))
	must(t, os.WriteFile(root+"/A/a.md", []byte("~~~\n# hidden"), 0600))
	must(t, os.WriteFile(root+"/A.md", nil, 0600))
	must(t, os.WriteFile(root+"/"+home, []byte("# α"), 0600))
	must(t, os.WriteFile(root+"/z.MD", []byte("# ignored"), 0600))
	must(t, os.WriteFile(root+"/Ω\".md", []byte("## β"), 0600))
	check(t, `[["Start Here.md",[[1,"α"]]]]`+"\n", "Home", root)
	check(t, `[["A.md",[]],["A/a.md",[]],["Start Here.md",[[1,"α"]]],["Ω\".md",[[2,"β"]]]]`+"\n", "Folder", root)
	if run([]string{"Home", root}, shortWriter{}) != io.ErrShortWrite {
		t.Fatal("ignored short write")
	}
	must(t, os.WriteFile(root+"/zz.md", []byte{0xc0, 0x80}, 0600))
	check(t, "", "Folder", root)
	must(t, os.WriteFile(root+"/"+home, []byte{0xff}, 0600))
	check(t, "", "Home", root)
}

func TestFileTypesAndLimits(t *testing.T) {
	root := t.TempDir()
	target := t.TempDir() + "/external"
	must(t, os.WriteFile(target, []byte("# external"), 0600))
	note := root + "/" + home
	for _, link := range []func(string, string) error{os.Symlink, os.Link} {
		must(t, link(target, note))
		check(t, "", "Home", root)
		check(t, "", "Folder", root)
		check(t, "", "Zip", note)
		must(t, os.Remove(note))
	}
	must(t, syscall.Mkfifo(note, 0600))
	check(t, "", "Home", root)
	check(t, "", "Folder", root)
	must(t, os.Remove(note))
	must(t, os.WriteFile(note, nil, 0600))
	must(t, os.Truncate(note, maxPage+1))
	check(t, "", "Home", root)
	check(t, "", "Folder", root)
	must(t, os.Truncate(note, maxArchive+1))
	check(t, "", "Zip", note)
	if _, err := zipPages(make([]*zip.File, maxEntries+1)); err != errLimit {
		t.Fatal("entry limit")
	}
}

type entry struct {
	name, text string
	mode       os.FileMode
}

func archive(t *testing.T, entries ...entry) []byte {
	t.Helper()
	var buf bytes.Buffer
	z := zip.NewWriter(&buf)
	for _, e := range entries {
		h := &zip.FileHeader{Name: e.name, Method: zip.Store}
		h.SetMode(e.mode | 0600)
		w, err := z.CreateHeader(h)
		must(t, err)
		_, err = w.Write([]byte(e.text))
		must(t, err)
	}
	must(t, z.Close())
	return buf.Bytes()
}

func TestZIP(t *testing.T) {
	file := t.TempDir() + "/vault.zip"
	verify := func(data []byte, want string) {
		t.Helper()
		must(t, os.WriteFile(file, data, 0600))
		check(t, want, "Zip", file)
	}
	first := entry{prefix + "a.md", "# payload", 0}
	good := archive(t, entry{prefix, "", os.ModeDir}, entry{prefix + "π.md", "## π", 0}, first, entry{"elsewhere.md", "# outside", 0})
	verify(good, `[["a.md",[[1,"payload"]]],["π.md",[[2,"π"]]]]`+"\n")
	verify(bytes.Replace(good, []byte("payload"), []byte("damaged"), 1), "")
	verify(archive(t), "[]\n")
	verify([]byte("not ZIP"), "")
	verify(archive(t, first, first), "")
	verify(archive(t, first, entry{prefix + "a.md/child.md", "", 0}), "")
	verify(archive(t, first, entry{prefix + "b.md", "\xed\xa0\x80", 0}), "")
	verify(archive(t, first, entry{prefix + "bad", "outside", os.ModeSymlink}), "")
	verify(archive(t, first, entry{prefix + "pipe", "", os.ModeNamedPipe}), "")
	for _, name := range []string{"../outside", "/root", "a//b", "a/./b", "a/../b", "a\\b", "C:/ab", "bad\x00", "bad\xff", strings.Repeat("x/", maxDepth) + "y", strings.Repeat("x", maxName+1)} {
		verify(archive(t, first, entry{name, "", 0}), "")
	}
}
