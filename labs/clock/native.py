"""Optional fixed-width backend for the polynomial clock.

Compile the adjacent C++17 source once per engine. The resulting shared
library is loaded from a private temporary directory and is never cached.
"""

import ctypes as ct
import os
from operator import index
from pathlib import Path
import shlex
import subprocess
import sys
from tempfile import TemporaryDirectory

if __package__:
    from .kernel import PythonClock,DIMS
else:
    from kernel import PythonClock,DIMS


class NativeClock(PythonClock):
    """Same public operations as PythonClock, with opaque compiled actions."""

    def __init__(self,bits=64):
        if sys.byteorder!='little' or os.name!='posix':
            raise RuntimeError("The C++ backend needs little-endian POSIX")
        if not 1<=index(bits)<=4096:
            raise ValueError("The C++ backend supports 1 through 4096 bits")
        self.width = 8*((bits+63)//64)
        self.nbytes = 60*self.width
        super().__init__(bits)
        with TemporaryDirectory() as folder:
            binary = Path(folder)/'kernel.so'
            source = Path(__file__).with_name('native.cpp')
            flags = ['-shared']
            if sys.platform=='darwin':
                sdk = subprocess.check_output(['xcrun','--show-sdk-path'],text=True).strip()
                flags = ['-dynamiclib','-isysroot',sdk]
            command = shlex.split(os.environ.get('CXX','c++'))
            command += ['-std=c++17','-O3','-fPIC',*flags,f'-DBITS={bits}',str(source),'-o',str(binary)]
            subprocess.run(command,check=True)
            self.lib = ct.CDLL(str(binary))
        for fun in (self.lib.clock_apply,self.lib.clock_product):
            fun.argtypes = (ct.c_void_p,ct.c_char_p,ct.c_char_p)
            fun.restype = None
        self.lib.clock_batch.argtypes = (ct.c_void_p,ct.c_char_p,ct.c_char_p,ct.c_uint64)
        self.lib.clock_batch.restype = None

    def compile(self,coefficients):
        data = super().compile(coefficients)
        return b''.join(x.to_bytes(self.width,'little') for row in data for x in row)

    def _check(self,action):
        if type(action) is not bytes or len(action)!=self.nbytes:
            raise ValueError("Invalid compiled action size or type")

    def coefficients(self,action):
        self._check(action)
        w = self.width
        values = iter(int.from_bytes(action[i:i+w],'little') for i in range(0,len(action),w))
        return tuple(tuple(next(values) for _ in range(size)) for size in (4,)+DIMS)

    def compose(self,first,second):
        self._check(first)
        self._check(second)
        if first is self.identity or second is self.identity:
            return second if first is self.identity else first
        result = ct.create_string_buffer(self.nbytes)
        self.lib.clock_product(result,first,second)
        return result.raw

    def batch(self,actions):
        """Bind an action sequence to a single call across the native boundary."""
        sequence = tuple(actions)
        for action in sequence:
            self._check(action)
        packed = b''.join(sequence)
        size = len(sequence)
        w = self.width

        def run(state):
            data = b''.join(x.to_bytes(w,'little') for x in self.normalize(state))
            result = ct.create_string_buffer(7*w)
            self.lib.clock_batch(result,packed,data,size)
            data = result.raw
            return tuple(int.from_bytes(data[i:i+w],'little') for i in range(0,len(data),w))

        return run

    def apply(self,action,state):
        self._check(action)
        w = self.width
        data = b''.join(x.to_bytes(w,'little') for x in self.normalize(state))
        result = ct.create_string_buffer(7*w)
        self.lib.clock_apply(result,action,data)
        data = result.raw
        return tuple(int.from_bytes(data[i:i+w],'little') for i in range(0,len(data),w))
