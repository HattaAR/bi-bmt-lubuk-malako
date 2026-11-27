"""Read the working directory of one Windows process without changing its state."""
import ctypes as c
from ctypes import wintypes as w
import sys
pid=int(sys.argv[1]); k=c.WinDLL('kernel32',use_last_error=True); n=c.WinDLL('ntdll')
k.OpenProcess.restype=w.HANDLE
handle=k.OpenProcess(0x410,False,pid)
if not handle: raise OSError(c.get_last_error())
class PBI(c.Structure):
    _fields_=[('reserved',c.c_void_p),('peb',c.c_void_p),('r2',c.c_void_p*2),('pid',c.c_void_p),('r3',c.c_void_p)]
def read(address,size):
    buf=c.create_string_buffer(size); count=c.c_size_t()
    if not k.ReadProcessMemory(w.HANDLE(handle),c.c_void_p(address),buf,size,c.byref(count)): raise OSError(c.get_last_error())
    return buf.raw
try:
    info=PBI(); n.NtQueryInformationProcess(w.HANDLE(handle),0,c.byref(info),c.sizeof(info),None)
    params=int.from_bytes(read(info.peb+0x20,8),'little')
    path=read(params+0x38,16); size=int.from_bytes(path[:2],'little'); address=int.from_bytes(path[8:16],'little')
    print('cwd:',read(address,size).decode('utf-16-le'))
finally:
    k.CloseHandle(w.HANDLE(handle))
