package parser

import (
	"bytes"
	"math/rand"
	"slices"
	"strconv"
	"strings"
	"testing"
)

func accepted(t *testing.T, raw []byte, names []string, want [][][4]int64) [][][4]int64 {
	t.Helper()
	saved, keys := bytes.Clone(raw), slices.Clone(names)
	got, ok := Read(raw, names)
	if !bytes.Equal(raw, saved) || !slices.Equal(names, keys) {
		t.Fatal("input modified on success")
	}
	if !ok || len(got) != len(want) {
		t.Fatalf("unexpected status %v or table count %d for %d bytes", ok, len(got), len(raw))
	}
	for i := range want {
		if got[i] == nil || !slices.Equal(got[i], want[i]) {
			t.Fatalf("wrong rows in table %d for %d input bytes", i, len(raw))
		}
	}
	return got
}

func rejected(t *testing.T, raw []byte, names []string) {
	t.Helper()
	saved, keys := bytes.Clone(raw), slices.Clone(names)
	got, ok := Read(raw, names)
	if ok || got != nil {
		t.Fatalf("invalid input accepted or partial data returned for %.96q", raw)
	}
	if !bytes.Equal(raw, saved) || !slices.Equal(keys, names) {
		t.Fatal("input modified on failure")
	}
}

func TestEscapedKeysAndOwnership(t *testing.T) {
	names := []string{"a", "aB", "A", "_z"}
	data := []byte(`{"\u0061B":[[-0,0,-1000000,1000000]],"a":[[1,2,3,4]],"\u005F\u007a":[],"\u0041":[]}`)
	want := [][][4]int64{{{1, 2, 3, 4}}, {{0, 0, -1000000, 1000000}}, {}, {}}
	got := accepted(t, data, names, want)
	got[1] = append(got[1], [4]int64{99})
	if got[0][0] != want[0][0] {
		t.Fatal("append overwrote the following table")
	}
	got[0][0][0] = 72
	accepted(t, data, names, want)
	accepted(t, []byte(" \r\n { \t\"a\" \n : \r [ \n [ 1 , -0 , \t-2 , 3 ] ] } \t"),
		[]string{"a"}, [][][4]int64{{{1, 0, -2, 3}}})
	accepted(t, []byte(`{"b":[],"a":[]}`), []string{"a", "b"}, [][][4]int64{{}, {}})
}

func TestGeneratedTables(t *testing.T) {
	r := rand.New(rand.NewSource(37427))
	identifiers := []string{"a", "a2", "A", "_zone", "a2Z"}
	spaces := []string{"", "\n", "\r\n", " ", "\t", " \n\t\r"}
	for trial := 0; trial < 640; trial++ {
		names := identifiers[:1+trial%5]
		want := make([][][4]int64, len(names))
		var b strings.Builder
		write := func(token string) {
			if trial%3 != 0 {
				b.WriteString(spaces[r.Intn(len(spaces))])
			}
			b.WriteString(token)
		}
		write("{")
		for field, idx := range r.Perm(len(names)) {
			if field > 0 {
				write(",")
			}
			write("\"")
			for _, ch := range []byte(names[idx]) {
				if r.Intn(3) == 0 {
					b.WriteString("\\u00")
					b.WriteString(strconv.FormatUint(uint64(ch), 16))
				} else {
					b.WriteByte(ch)
				}
			}
			b.WriteByte('"')
			write(":")
			write("[")
			rows := make([][4]int64, r.Intn(8))
			for j := range rows {
				if j > 0 {
					write(",")
				}
				write("[")
				for k := range rows[j] {
					if k > 0 {
						write(",")
					}
					v := int64(r.Intn(2000001) - 1000000)
					switch r.Intn(8) {
					case 0:
						v = 1000000
					case 1:
						v = -1000000
					case 2, 3:
						v = 0
					}
					rows[j][k] = v
					if v == 0 && r.Intn(2) == 0 {
						write("-0")
					} else {
						write(strconv.FormatInt(v, 10))
					}
				}
				write("]")
			}
			want[idx] = rows
			write("]")
		}
		write("}")
		write("")
		accepted(t, []byte(b.String()), names, want)
	}
}

func TestMalformed(t *testing.T) {
	one := []string{"a"}
	for _, s := range []string{
		"", " \r\t\n", "null", "[]", "{}", "{", "}", `{a:[]}`, `{'a':[]}`,
		`{"":[] }`, `{"A":[]}`, `{"a2":[]}`, `{"\u0041":[]}`, `{"a\u0000":[]}`,
		`{"\x61":[]}`, `{"\u006g":[]}`, `{"\u00a1":[]}`, `{"\uD800":[]}`,
		`{"\u00061":[]}`, `{"\u061":[]}`, `{"\a":[]}`, `{"\u0061X":[]}`,
		`{"a" []}`, `{"a"::[]}`, `{"a":null}`, `{"a":{}}`, `{"a":0}`,
		`{"a":[],}`, `{"a":[],"a":[]}`, `{"a":[],"b":[]}`, `{"a":[]}{ }`,
		`{"a":[]}//comment`, `{"a":/*c*/[]}`, `{"a":[]]`, `{"a":[,]}`,
		`{"a":[[]]}`, `{"a":[0]}`, `{"a":[1,2,3,4]}`, `{"a":[[1,2,3]]}`,
		`{"a":[[1,2,3,4,5]]}`, `{"a":[[1,2,3,4,]]}`, `{"a":[[1,2,3,4],]}`,
		`{"a":[[1,2,3,4][0,0,0,0]]}`, `{"a":[[[1,2,3,4]]]}`,
		`{"a":[[1 2,3,4]]}`, `{"a":[[1,,3,4]]}`, `{"a":[[1:2,3,4]]}`,
		`{"a":[[0,0,0,0],null]}`, `{"a":[[1,2,3,4],,[1,2,3,4]]}`,
		"{\f\"a\":[]}", "{\"a\":\v[]}", "{\"a\":[]}\x00", "{\"a\x00\":[]}",
		"{\"\xff\":[]}", "\ufeff{\"a\":[]}", "{\"a\":\u00a0[]}",
	} {
		rejected(t, []byte(s), one)
	}
	for _, s := range []string{
		`{"a":[]}`, `{"a":[],"a":[]}`, `{"\u0061":[],"a":[]}`,
		`{"a":[[1,2,3,4]],"\u0061":[]}`, `{"a":[],"c":[]}`,
		`{"b":[] "a":[]}`, `{"a":[],"b":[],"q":[]}`,
	} {
		rejected(t, []byte(s), []string{"a", "b"})
	}
	for _, bad := range []string{
		"", "-", "+0", "+1", "- 1", "--1", "00", "01", "-00", "-01", "0x2",
		"1_0", ".4", "4.", "1.0", "1e0", "-1E+2", "true", "null", "NaN",
		`"1"`, "[]", "{}", "-1000001", "1000001", "9223372036854775808",
		"-9223372036854775809", strings.Repeat("9", 65536), "-" + strings.Repeat("0", 65536),
	} {
		for j := 0; j < 4; j++ {
			fields := []string{"1", "-0", "9", "-11"}
			fields[j] = bad
			rejected(t, []byte(`{"a":[[`+strings.Join(fields, ",")+`]]}`), one)
		}
	}
}

func TestEveryTruncation(t *testing.T) {
	data := []byte(`{"\u0061":[[-1000000,-0,3,1000000],[1,2,3,4]],"ab":[]}`)
	names := []string{"a", "ab"}
	accepted(t, data, names, [][][4]int64{{{-1000000, 0, 3, 1000000}, {1, 2, 3, 4}}, {}})
	for end := 0; end < len(data); end++ {
		rejected(t, data[:end:end], names)
	}
}

func TestBounds(t *testing.T) {
	one := []string{"a"}
	padded := bytes.Repeat([]byte{' '}, (8<<20)+1)
	copy(padded, `{"a":[]}`)
	accepted(t, padded[:(8<<20)-1], one, [][][4]int64{{}})
	accepted(t, padded[:8<<20], one, [][][4]int64{{}})
	rejected(t, padded, one)

	const row = "[1,-2,3,-0]"
	rows := func(n int) string {
		return "[" + strings.Repeat(row+",", n-1) + row + "]"
	}
	names := []string{"a", "b", "c", "d", "e"}
	tables := make([]string, len(names))
	expected := make([][][4]int64, len(names))
	for j, name := range names {
		count := 16384
		tables[j] = `"` + name + `":` + rows(count)
		expected[j] = make([][4]int64, count)
		for i := range expected[j] {
			expected[j][i] = [4]int64{1, -2, 3, 0}
		}
	}
	accepted(t, []byte("{"+strings.Join(tables, ",")+"}"), names, expected)
	accepted(t, []byte(`{"a":`+rows(16383)+"}"), one, [][][4]int64{expected[0][:16383]})
	rejected(t, []byte(`{"a":`+rows(16385)+"}"), one)
	rejected(t, []byte(`{"a":`+rows(16385)+`,"b":[]}`), []string{"a", "b"})
	rejected(t, []byte(`{"a":`+strings.Repeat("[", 90000)), one)
}
