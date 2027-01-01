"""Repeat the offline check on small examples with matching and changed files."""
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main


def load_checker():
    spec = spec_from_file_location("release_checker", Path(__file__).with_name("check.py"))
    check = module_from_spec(spec)
    spec.loader.exec_module(check)
    return check


class ReleaseDirectory(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.release = self.root / "v0.1.0"
        self.release.mkdir()
        self.check = load_checker()
        self.check.HERE = self.root
        self.example = self.release / "example.txt"
        self.example.write_bytes(b"one\n")
        self.sums = self.release / "SHA256SUMS"
        self.sums.write_text(sha256(self.example.read_bytes()).hexdigest() + "  example.txt\n",
                             encoding="ascii")
        self.index = self.root / "files.tsv"
        self.make_index()

    def make_index(self):
        lines = ["\t".join(self.check.HEADER)]
        for p in (self.example, self.sums):
            data = p.read_bytes()
            lines.append("\t".join(("v0.1.0", "a"*40, p.name, str(len(data)),
                                    sha256(data).hexdigest(), self.check.URL + "v0.1.0/" + p.name)))
        self.index.write_text("\n".join(lines) + "\n", encoding="ascii")

    def run_check(self):
        return self.check.verify(self.release, "v0.1.0", self.check.records()["v0.1.0"])

    def test_ok_with_notes(self):
        (self.release / "README.md").write_text("Local notes", encoding="ascii")
        self.assertEqual(self.run_check(), (2, self.sums.stat().st_size + 4))

    def test_changed_bytes_same_size(self):
        self.example.write_bytes(b"two\n")
        with self.assertRaisesRegex(ValueError, "Checksum mismatch"):
            self.run_check()

    def test_wrong_size(self):
        self.example.write_bytes(b"three\n")
        with self.assertRaisesRegex(ValueError, "Wrong size"):
            self.run_check()

    def test_missing(self):
        self.example.unlink()
        with self.assertRaisesRegex(ValueError, "Missing file"):
            self.run_check()

    def test_wrong_checksum_list(self):
        self.sums.write_text("0"*64 + "  example.txt\n", encoding="ascii")
        self.make_index()
        with self.assertRaisesRegex(ValueError, "File list differs"):
            self.run_check()

    def test_missing_checksum_record(self):
        rows = self.index.read_text(encoding="ascii").splitlines()
        self.index.write_text("\n".join(rows[:2]) + "\n", encoding="ascii")
        with self.assertRaisesRegex(ValueError, "Missing checksum list"):
            self.run_check()

    def test_duplicate_record(self):
        rows = self.index.read_text(encoding="ascii").splitlines()
        self.index.write_text("\n".join(rows + [rows[1]]) + "\n", encoding="ascii")
        with self.assertRaisesRegex(ValueError, "Repeated name"):
            self.run_check()


if __name__ == "__main__":
    main()
