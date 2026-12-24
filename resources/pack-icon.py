#!/usr/bin/env python3
"""pack-icon.py FILE.icns: makes it smaller, with every point as it was. iconutil hardly compresses.

128x128@2x and 256x256@2x are the same pictures as 256x256 and 512x512, and have to stay: without them the Finder's icons are
drawn from another size.
"""
import struct
import sys
import zlib


def guess(way, left, above, corner):
    """What a PNG's filter expects a byte to be."""
    if way < 4:
        return (0, left, above, (left + above) // 2)[way]
    near = [abs(left + above - corner - it) for it in (left, above, corner)]
    return (left, above, corner)[near.index(min(near))]


def lines(png):
    """The points of a picture, four bytes each, line by line."""
    at, packed, wide = 8, b"", struct.unpack(">I", png[16:20])[0] * 4
    while at < len(png):
        size = struct.unpack(">I", png[at:at + 4])[0]
        if png[at + 4:at + 8] == b"IDAT":
            packed += png[at + 8:at + 8 + size]
        at += size + 12
    raw, above, all_ = zlib.decompress(packed), bytes(wide), []
    for start in range(0, len(raw), wide + 1):
        line = bytearray(raw[start + 1:start + 1 + wide])
        for x in range(wide):
            left, corner = (line[x - 4], above[x - 4]) if x > 3 else (0, 0)
            line[x] = (line[x] + guess(raw[start], left, above[x], corner)) & 255
        above = bytes(line)
        all_.append(above)
    return all_


def smaller(png):
    if png[24:29] != b"\x08\x06\0\0\0":
        sys.exit("pack-icon.py: only for 8 bits of red, green, blue and alpha")
    above, ways = bytes(len(lines(png)[0])), []
    for line in lines(png):
        before, corner = bytes(4) + line, bytes(4) + above
        ways.append([bytes([way]) + bytes((it - guess(way, before[x], above[x], corner[x])) & 255 for x, it in enumerate(line))
                     for way in range(5)])
        above = line
    # The same filter for every line, or for each line the one that compresses best by itself.
    tries = [b"".join(it[way] for it in ways) for way in range(5)]
    tries.append(b"".join(min(it, key=lambda one: len(zlib.compress(one, 9))) for it in ways))
    best = min((zlib.compress(it, 9) for it in tries), key=len)

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    new = png[:8] + chunk(b"IHDR", png[16:29]) + chunk(b"sRGB", b"\0") + chunk(b"IDAT", best) + chunk(b"IEND", b"")
    assert lines(new) == lines(png)
    return new


if __name__ == "__main__":
    with open(sys.argv[1], "rb") as file:
        icon = file.read()
    parts, at = {}, 8
    while at < len(icon):
        size = struct.unpack(">I", icon[at + 4:at + 8])[0]
        parts[icon[at:at + 4]] = icon[at + 8:at + size]
        at += size
    body = b""
    for kind, data in parts.items():
        data = smaller(data) if data.startswith(b"\x89PNG") else data
        body += kind + struct.pack(">I", len(data) + 8) + data
    with open(sys.argv[1], "wb") as file:
        file.write(b"icns" + struct.pack(">I", len(body) + 8) + body)
