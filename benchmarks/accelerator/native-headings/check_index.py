"""Check a trusted native build inside the complete published link indexer. No timings."""
import argparse
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys
import sysconfig

STUDY = Path(__file__).resolve().parents[1] / "real-docs"
sys.path.insert(0, str(STUDY))
import corpus
from corpus import digest, need, wire
import links
import protocol
import worker
import workload


def load(name, path):
    need(path.is_file() and not path.is_symlink(), "missing or linked module")
    spec = spec_from_file_location(name, path)
    need(spec and spec.loader, "unsupported module")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reject(call):
    try:
        call()
    except TypeError:
        return
    raise ValueError("expected TypeError")


def edge_checks(native):
    class Text(str):
        pass

    class Pages(tuple):
        pass

    cases = ("", "# A# ##\n# 🚀\0\ud800", "~~~~\n~~~\n# hidden", "#\n##\t\r", "# repeated\n"*80)
    expected = tuple(map(workload.headings, cases))
    reject(lambda: native.headings(Text("# subclass")))
    reject(lambda: native.headings(text="# keyword"))
    reject(lambda: native.batch(Pages(cases)))
    reject(lambda: native.batch(list(cases)))
    reject(lambda: native.batch(cases + (Text("# subclass"),)))
    reject(lambda: native.batch(cases + (None,)))
    need(native.batch(()) == (), "empty batch")
    got = native.batch(cases)
    need(type(got) is tuple and got == expected and tuple(map(native.headings, cases)) == expected,
         "state or result changed after type errors")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary_dir", type=Path)
    folder = parser.parse_args().binary_dir.resolve(strict=True)
    lock = protocol.registered()
    docs = corpus.documents(repository=corpus.ROOT)
    audit, answers = links.analyze(docs)
    need(wire(audit) == wire(lock["audit"]), "public corpus or links changed")

    # Do not put the build directory on sys.path. Change one binding in a private copy.
    extension = folder / ("_fastheadings" + sysconfig.get_config_var("EXT_SUFFIX"))
    native = load("_fastheadings", extension)
    modified = load("_indexed_with_native", STUDY / "workload.py")
    modified.headings = native.headings

    for case in links.CASES:
        events, pages = links.payload(docs, audit, case)
        expected = audit["cases"][case]
        reply = modified.run("Indexed", events, pages)
        need(worker.shape(reply, len(events)) and wire(reply) == answers[case],
             case + " native index differs from independent answers")
        for method in ("Direct", "Indexed"):
            control = workload.run(method, events, pages)
            need(worker.shape(control, len(events)) and reply == control, case + " mismatch with " + method)
        paths = {path for path, _ in reply}
        count = sum(len(headings) for _, headings in reply)
        sha = digest(wire(reply))
        need(paths == set(pages) and count == expected["heading_rows"] and sha == expected["answer"],
             case + " incomplete index")
        print(case, len(reply), "links", len(paths), "pages", count, "headings", sha)
    edge_checks(native)
    print("Both complete ordered indexes agree. Native input rejection and recovery passed.")


if __name__ == "__main__":
    main()
