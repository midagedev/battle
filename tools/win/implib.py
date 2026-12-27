"""implib.py OUT.dll NAME...: a PE32+ file that only says which functions a DLL of Windows has, for `rattle --image`.
The linker reads the export table and nothing else. It is never loaded or shipped."""
import struct, sys, os
out, names = sys.argv[1], sorted(sys.argv[2:], key=lambda s: s.encode())
n = len(names)
TEXT, EDATA = 0x1000, 0x2000
code = b"\xc3".ljust(16, b"\xcc") * n
funcs = 40; ptrs = funcs + 4*n; ords = ptrs + 4*n; strs = ords + 2*n
blob, at = b"", []
dll = os.path.basename(out).encode() + b"\0"
for s in [dll] + [x.encode() + b"\0" for x in names]:
    at.append(EDATA + strs + len(blob)); blob += s
ed = struct.pack("<IIHHIIIIIII", 0, 0, 0, 0, at[0], 1, n, n, EDATA+funcs, EDATA+ptrs, EDATA+ords)
ed += b"".join(struct.pack("<I", TEXT + 16*i) for i in range(n))
ed += b"".join(struct.pack("<I", a) for a in at[1:]) + b"".join(struct.pack("<H", i) for i in range(n)) + blob
pad = lambda b, a: b + b"\0" * (-len(b) % a)
t, e = pad(code, 512), pad(ed, 512)
up = lambda x: (x + 4095) // 4096 * 4096
assert len(t) <= 4096
dos = b"MZ".ljust(60, b"\0") + struct.pack("<I", 64)
coff = struct.pack("<HHIIIHH", 0x8664, 2, 0, 0, 0, 240, 0x2022)
opt = struct.pack("<HBBIIIIIQIIHHHHHHIIIIHHQQQQII", 0x20b, 14, 0, len(t), len(e), 0, 0, TEXT, 0x180000000, 4096, 512,
    6, 0, 0, 0, 6, 0, 0, EDATA + up(len(ed)), 512, 0, 2, 0x160, 1<<20, 4096, 1<<20, 4096, 0, 16)
opt += struct.pack("<II", EDATA, len(ed)) + b"\0" * 8 * 15
sec = lambda nm, v, rva, raw, off, fl: struct.pack("<8sIIIIIIHHI", nm, v, rva, raw, off, 0, 0, 0, 0, fl)
head = pad(dos + b"PE\0\0" + coff + opt + sec(b".text", len(code), TEXT, len(t), 512, 0x60000020)
    + sec(b".edata", len(ed), EDATA, len(e), 512 + len(t), 0x40000040), 512)
assert len(head) == 512 and len(opt) == 240
open(out, "wb").write(head + t + e)
