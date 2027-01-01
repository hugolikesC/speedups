"""Compare a small first import with a complete compiler loaded on demand."""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory
from shutil import copyfile

HERE=Path(__file__).resolve().parent
ORIGINAL=HERE.parent/"patchwork"

# The Rust front end declines a request needing either compiler. The C bridge
# retries such requests with the unmodified full engine in the adjacent file.
STUBS="""
mod compiler {
    use crate::reader::{Rule,Scan};
    pub fn resume(_: &Rule, _: &[i64], _: usize, _: bool) -> Result<(Vec<i64>,usize),String> {
        Err("request needs the full engine".into())
    }
    pub fn native(_: &Scan,_: &[u8]) -> Result<Vec<i64>,String> {
        Err("request needs the full engine".into())
    }
}
"""


def bridge():
    text=(HERE.parent/"binding.c").read_text()
    limit=text.index("static int integer(")
    assert text.count("int32_t status = firststep_v1(")==1
    text=text.replace("int32_t status = firststep_v1(","int32_t status = deferred(")
    text=text.replace("return decode(status, out, report);",
                      "if (status == -1 && PyErr_Occurred()) return NULL;\n    return decode(status, out, report);")
    return text[:limit]+(HERE/"defer.h").read_text()+"\n"+text[limit:]


def build(target,dest,full):
    payload=full.resolve()/"firststep.abi3.so"
    if not payload.is_file():
        raise FileNotFoundError(payload)
    dest.mkdir(parents=True,exist_ok=False)
    shared=HERE.parent.parent
    source=(ORIGINAL/"lib.rs").read_text()
    start=source.index("mod compiler {")
    end=source.index("mod stepfast {",start)
    source=(source[:start]+STUBS+"\n"+source[end:]).replace(
        "#![cfg_attr(test, allow(dead_code))]","#![allow(dead_code)]")
    with TemporaryDirectory() as temporary:
        tree=Path(temporary).resolve()
        # Every dependency remains linked to its original checked source.
        # Only the crate root and which functions it calls have changed.
        folder=tree/"firststep/loading"
        folder.mkdir(parents=True)
        for name in ("first-process","bytes"):
            (tree/name).symlink_to(shared/name,target_is_directory=True)
        for name in ("motifs","skips","segments"):
            (folder.parent/name).symlink_to(HERE.parent/name,target_is_directory=True)
        for name in ("stitch.rs","pieces.rs"):
            (folder/name).symlink_to(ORIGINAL/name)
        (folder/"lib.rs").write_text(source)
        (folder.parent/"binding.c").write_text(bridge())
        recipe=HERE.parent/"segments/build.py"
        ns={"__file__":str(folder/"build.py"),"__name__":"measure_build"}
        exec(compile(recipe.read_bytes(),str(recipe),"exec"),ns)
        # Resolve only the private crate root via the temporary layout.
        # Driver generation needs the genuine, complete source checkout.
        ns["interfaces"]=run_path(str(recipe))["interfaces"]
        ns["BASE"]=folder.parent
        ns["BYTES"]=shared/"bytes"
        ns["CORE"]=shared/"first-process/native/hybrid"
        ns["build"](target.resolve(),dest.resolve(),"module",True)
    fallback=dest/"firststep-complete.so"
    copyfile(payload,fallback)
    assert fallback.read_bytes()==payload.read_bytes()


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("target",type=Path,help="the existing locked target used by the full engine")
    cli.add_argument("dest",type=Path)
    cli.add_argument("full",type=Path,help="folder with the matching 0.3.0 module")
    args=cli.parse_args()
    build(args.target,args.dest,args.full)
