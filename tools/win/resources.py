"""resources.py FILE.exe VERSION ICON.ico: puts what Windows reads of a program into a PE file, as the linker has no option for that: the
manifest, the icon, and the name and version that Explorer shows. And it says how large a stack is, for which `--stack-size` does nothing.

With this manifest Windows gives the program no console of its own, but leaves it the one that it is typed in, so that one file is a window
and a command line. Windows 11 24H2 and later know that."""
import struct, sys

MANIFEST = b"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<assembly xmlns="urn:schemas-microsoft-com:asm.v1" manifestVersion="1.0">
  <dependency><dependentAssembly><assemblyIdentity type="win32" name="Microsoft.Windows.Common-Controls" version="6.0.0.0"
    processorArchitecture="*" publicKeyToken="6595b64144ccf1df" language="*"/></dependentAssembly></dependency>
  <trustInfo xmlns="urn:schemas-microsoft-com:asm.v3"><security><requestedPrivileges>
    <requestedExecutionLevel level="asInvoker" uiAccess="false"/></requestedPrivileges></security></trustInfo>
  <compatibility xmlns="urn:schemas-microsoft-com:compatibility.v1"><application>
    <supportedOS Id="{8e0f7a12-bfb3-4fe8-b9a5-48fd50a15a9a}"/></application></compatibility>
  <application xmlns="urn:schemas-microsoft-com:asm.v3"><windowsSettings>
    <consoleAllocationPolicy xmlns="http://schemas.microsoft.com/SMI/2024/WindowsSettings">detached</consoleAllocationPolicy>
    <dpiAwareness xmlns="http://schemas.microsoft.com/SMI/2016/WindowsSettings">PerMonitorV2</dpiAwareness>
    <longPathAware xmlns="http://schemas.microsoft.com/SMI/2016/WindowsSettings">true</longPathAware>
  </windowsSettings></application>
</assembly>
"""

path, version, icon = sys.argv[1:]
up = lambda n, to: (n + to - 1) // to * to


def block(key, value=b"", is_text=False, below=()):
    """A block of a VERSIONINFO: its length, that of its value, whether that is text, its key, the value and the blocks in it."""
    head = key.encode("utf-16-le") + b"\0\0"
    data = head + bytes(-(6 + len(head)) % 4) + value
    for it in below:
        data += bytes(-(6 + len(data)) % 4) + it
    return struct.pack("<HHH", 6 + len(data), len(value) // 2 if is_text else len(value), is_text) + data


def version_info():
    numbers = [int(it) for it in version.split("-")[0].split(".")] + [0]
    # What comes before a release is a number too, so that a later one is higher: beta.2 is 0.1.0.2.
    if "-" in version:
        numbers[3] = int(version.rsplit(".", 1)[1])
    high, low = numbers[0] << 16 | numbers[1], numbers[2] << 16 | numbers[3]
    fixed = struct.pack("<13I", 0xFEEF04BD, 0x10000, high, low, high, low, 0x3F, 2 if "-" in version else 0, 0x40004, 1, 0, 0, 0)
    texts = {"CompanyName": "midagedev", "FileDescription": "battle", "FileVersion": version, "InternalName": "battle",
             "LegalCopyright": "MIT License, (c) 2026 midagedev", "OriginalFilename": "battle.exe", "ProductName": "battle", "ProductVersion": version}
    strings = [block(name, (text + "\0").encode("utf-16-le"), True) for name, text in texts.items()]
    return block("VS_VERSION_INFO", fixed, below=[
        block("StringFileInfo", is_text=True, below=[block("040904B0", is_text=True, below=strings)]),
        block("VarFileInfo", is_text=True, below=[block("Translation", struct.pack("<HH", 0x409, 1200))])])


with open(icon, "rb") as file:
    ico = file.read()
images, group = {}, ico[:6]
for n in range(struct.unpack_from("<H", ico, 4)[0]):
    kind, size, place = struct.unpack_from("<8sII", ico, 6 + 16 * n)
    images[n + 1] = ico[place:place + size]
    # In a program the number of the picture stands where a file has its place.
    group += struct.pack("<8sIH", kind, size, n + 1)
# By kind and number, each in order: 3 is a picture, 14 an icon of several, 16 the version, 24 the manifest.
KINDS = {3: images, 14: {1: group}, 16: {1: version_info()}, 24: {1: MANIFEST}}


def tree(address):
    """Three levels: kinds, numbers and one language. Then where each is, and all of them."""
    items = [(kind, number, data) for kind, all_ in KINDS.items() for number, data in all_.items()]
    level = lambda count: struct.pack("<IIHHHH", 0, 0, 0, 0, 0, count)
    seconds = 16 + 8 * len(KINDS)
    thirds = seconds + sum(16 + 8 * len(it) for it in KINDS.values())
    leaves = thirds + 24 * len(items)
    begin = leaves + 16 * len(items)
    first, second, third, leaf, all_ = level(len(KINDS)), b"", b"", b"", b""
    done = 0
    for kind, of in KINDS.items():
        first += struct.pack("<II", kind, 0x80000000 | seconds + len(second))
        second += level(len(of))
        for number, data in of.items():
            second += struct.pack("<II", number, 0x80000000 | thirds + 24 * done)
            third += level(1) + struct.pack("<II", 0x409, leaves + 16 * done)
            leaf += struct.pack("<IIII", address + begin + len(all_), len(data), 0, 0)
            all_ += data + bytes(-len(data) % 8)
            done += 1
    return first + second + third + leaf + all_


with open(path, "rb") as file:
    pe = bytearray(file.read())
at, = struct.unpack_from("<I", pe, 60)
assert pe[at:at + 4] == b"PE\0\0"
count, = struct.unpack_from("<H", pe, at + 6)
optional = at + 24
assert struct.unpack_from("<H", pe, optional)[0] == 0x20B
sections = optional + struct.unpack_from("<H", pe, at + 20)[0]
section, filing = struct.unpack_from("<II", pe, optional + 32)
resources = optional + 112 + 2 * 8
assert struct.unpack_from("<II", pe, resources) == (0, 0), "it has resources already"
ends, first = [], len(pe)
for n in range(count):
    size, start, raw, place = struct.unpack_from("<IIII", pe, sections + 40 * n + 8)
    ends.append(start + max(size, raw))
    if raw:
        first = min(first, place)
own = sections + 40 * count
assert own + 40 <= first, "no room for another section"
address, place = up(max(ends), section), up(len(pe), filing)
data = tree(address)
struct.pack_into("<8sIIIIIIHHI", pe, own, b".rsrc", len(data), address, up(len(data), filing), place, 0, 0, 0, 0, 0x40000040)
struct.pack_into("<H", pe, at + 6, count + 1)
# The linker has Windows take 8 MiB at once for the first thread and for each that Windows makes itself. 2 MiB is what Rust gives a thread; the
# most that was seen is 448 KiB (docs/WINDOWS.md). Of that 1 MiB is taken at once: Rattle's code may not touch the pages one after the other,
# which is how Windows adds the rest. A window has more than twenty threads, most of them Windows' own, and each takes that much.
STACK, AT_ONCE = 2 << 20, 1 << 20
assert struct.unpack_from("<QQ", pe, optional + 72) == (8 << 20, (8 << 20) - 0x2000), "the linker has another size for the stack now"
struct.pack_into("<QQ", pe, optional + 72, STACK, AT_ONCE)
struct.pack_into("<II", pe, resources, address, len(data))
struct.pack_into("<I", pe, optional + 56, up(address + len(data), section))
pe += bytes(place - len(pe)) + data + bytes(up(len(data), filing) - len(data))
with open(path, "wb") as file:
    file.write(pe)
