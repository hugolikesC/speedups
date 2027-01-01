"""Differential checks for a local build of direct_launch."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import signal
import subprocess
import sys

if not __debug__:
    raise RuntimeError("keep assertions enabled")
folder=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(folder))
import direct_launch as extension
assert Path(extension.__file__).resolve().parent==folder

count=0


def check(argv):
    global count
    ref=subprocess.run(argv,stdin=subprocess.DEVNULL,capture_output=True)
    result=extension.run(argv)
    assert result==(ref.returncode,ref.stdout,ref.stderr),argv[:1]
    assert tuple(map(type,result))==(int,bytes,bytes)
    count+=1
    return result


def error(kind,argv):
    global count
    try:
        extension.run(argv)
    except kind:
        count+=1
        return
    raise AssertionError(kind)


def python(code,*args):
    return [sys.executable,"-IBS","-bb","-c",code,*args]


before=len(os.listdir("/dev/fd"))
for argv in (["/usr/bin/true"],("/usr/bin/false",),[b"/bin/echo",b""],
             ["/usr/bin/printf","%s","line one\nline two, $abc, * ; & | {}"],
             ["/bin/echo","héllø 世界 🌱"],[b"/usr/bin/printf",b"%s",b"\x80\xff"],
             python("import sys;assert sys.stdin.buffer.read()==b'';sys.exit(17)"),
             python("import sys;print('xyz',file=sys.stderr);print('λ')"),
             python("import os,signal;os.kill(os.getpid(),signal.SIGTERM)"),
             python("import os;assert os.environ['DIRECT_TEST']=='731'"),
             python("import os;print(os.getcwd())"),
             python("import sys;print(repr(sys.argv[1:]))","",r"a\b",'a"b',"x y"),
             python("import sys;sys.stdout.buffer.write(bytes(range(256))*125)")):
    os.environ["DIRECT_TEST"]="731"
    check(argv)
del os.environ["DIRECT_TEST"]
for size in (0,1,1023,1024,1025,16383,16384,16385,65536,500000):
    check(python(f"import sys;sys.stdout.buffer.write(b'x'*{size});sys.stderr.buffer.write(b'y'*{size})"))
check(python("import sys\nfor _ in range(64):\n sys.stderr.buffer.write(b'a'*65536)\n sys.stdout.buffer.write(b'b'*65536)"))
check(python("import sys;sys.stdout.buffer.write(b'z'*(8*1024*1024))"))
for stream in ("stdout","stderr"):
    error(OverflowError,python(f"import sys;sys.{stream}.buffer.write(b'z'*(8*1024*1024+1))"))
for kind,args in ((TypeError,"/bin/echo"),(TypeError,iter(["/bin/echo"])),
                  (TypeError,["/bin/echo",42]),(TypeError,[Path("/bin/echo")]),
                  (ValueError,[]),(ValueError,["true"]),(ValueError,[""]),
                  (ValueError,["/usr/bin/true"]+["x"]*4096),
                  (ValueError,["/bin/echo","abc\0def"]),(ValueError,[b"/a\0b"]),
                  (FileNotFoundError,["/no-such-direct-launch-test/absent"])):
    error(kind,args)
with TemporaryDirectory() as tmp:
    path=Path(tmp)/"empty"
    path.write_bytes(b"")
    error(PermissionError,[str(path)])
    fd=os.open(path,os.O_RDONLY)
    try:
        os.set_inheritable(fd,True)
        code=("import os,sys,errno\ntry: os.fstat(int(sys.argv[1]))\n"
              "except OSError as e: assert e.errno==errno.EBADF\nelse: raise AssertionError('descriptor inherited')")
        assert check(python(code,str(fd)))==(0,b"",b"")
    finally:
        os.close(fd)
for _ in range(20):
    check(["/usr/bin/true"])
    error(FileNotFoundError,["/no-such-direct-launch-test/absent"])
assert len(os.listdir("/dev/fd"))==before
# This isolated test process has no other children. macOS can briefly
# report (0, 0) to WNOHANG during a failed spawn's kernel cleanup.
signal.alarm(5)
try:
    os.waitpid(-1,0)
except ChildProcessError:
    pass
else:
    raise AssertionError("unexpected live or unreaped child")
finally:
    signal.alarm(0)


def deny(event,args):
    if event=="subprocess.Popen":
        assert args==("/usr/bin/true",("/usr/bin/true",),None,None)
        raise PermissionError("test audit veto")


sys.addaudithook(deny)
error(PermissionError,["/usr/bin/true"])
print(sys.version.split()[0],count,"checks passed")
