package main

import "testing"

func TestReaderAgreement(t *testing.T) {
	for name, read := range readers {
		for _, inp := range []string{
			"[[0],[0],[]]", " [ [ -0 ] , [0] , [ [0,1000000000000000] ] ]\n",
			"[[1,0],[-1000000,1000000],[[1,-0],[0,15]]]",
		} {
			n, c, q, ok := read([]byte(inp))
			if !ok || n == nil || c == nil || q == nil {
				t.Fatalf("%s refused valid %q", name, inp)
			}
		}
		for _, inp := range []string{
			"", "[]", "[[1],[1],[]]", "[[],[],[]]", "[[0],[1,0],[]]", "[[0],[null],[]]",
			"[[0],[-1000001],[]]", "[[0],[1],[[1,0]]]", "[[0],[1],[[0,1000000000000001]]]",
			"[[0],[1],[[0,0,0]]]", "[[0],[1],[[0]]]", "[[0],[1],[]] []", "[[0],[1],[]]x",
			"[[0],[1],[[0,-1]]]", "[[0],[1],[[0,00]]]", "[[0],[1],[[0,2.0]]]",
			"[[0],[1],[[0,18446744073709551616]]]", "[[0],[1],[[-1,0]]]", "[[0],[+1],[]]",
		} {
			nx, c, q, ok := read([]byte(inp))
			if ok || nx != nil || c != nil || q != nil {
				t.Fatalf("%s accepted invalid %q", name, inp)
			}
		}
	}
}
