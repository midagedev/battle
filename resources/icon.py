#!/usr/bin/env python3
"""icon.py FOLDER.iconset | FILE.ico: draws battle's icon, at each size that a Mac or Windows wants, with Python's own library.

Agents stand side by side, as the block cursors of their terminals, and one puts its hand up. Each size is drawn for
itself: the small ones have fewer, thicker shapes that begin and end on whole pixels.
"""
import math
import struct
import sys
import zlib

TOP, BOTTOM = (0x2B, 0x32, 0x42), (0x10, 0x13, 0x1B)
REST_TOP, REST_BOTTOM = (0x9A, 0xA7, 0xBD), (0x6B, 0x78, 0x90)
UP_TOP, UP_BOTTOM = (0xFF, 0xCB, 0x52), (0xFF, 0x9A, 0x2E)


def box(x, y, left, top, right, bottom, radius, power=2.0):
    """How far a point is outside a box with round corners; less than zero inside."""
    dx = abs(x - (left + right) / 2) - (right - left) / 2 + radius
    dy = abs(y - (top + bottom) / 2) - (bottom - top) / 2 + radius
    if dx <= 0 or dy <= 0:
        return max(dx, dy) - radius
    return (dx ** power + dy ** power) ** (1 / power) - radius


def mix(a, b, t):
    t = min(1.0, max(0.0, t))
    return tuple(p + (q - p) * t for p, q in zip(a, b))


def shapes(size):
    """The plate's box, and each cursor's: left, top, right, bottom, radius, whether it is the one."""
    if size <= 16:
        return (1, 1, 15, 15, 4.0), [(2, 7, 5, 12, .8, 0), (6, 4, 10, 9, .8, 1), (11, 7, 14, 12, .8, 0)]
    if size <= 32:
        return (2, 2, 30, 30, 7.5), [(5, 14, 11, 24, 1.6, 0), (13, 7, 19, 17, 1.6, 1), (21, 14, 27, 24, 1.6, 0)]
    unit = size / 1024
    whole = (lambda v: round(v * unit)) if size <= 256 else (lambda v: v * unit)
    row = [(236, 448, 396, 736, 0), (432, 256, 592, 544, 1), (628, 448, 788, 736, 0)]
    return tuple(whole(v) for v in (100, 100, 924, 924)) + (228 * unit,), [
        tuple(whole(v) for v in it[:4]) + (38 * unit, it[4]) for it in row]


def draw(size):
    plate, cursors = shapes(size)
    unit = size / 1024
    rows = []
    for j in range(size):
        y, row = j + .5, bytearray([0])
        for i in range(size):
            x = i + .5
            away = box(x, y, *plate, 2.5)
            inside = min(1.0, max(0.0, .5 - away))
            color, alpha = (0, 0, 0), 0.0
            if inside < 1 and size > 32:
                # The shadow under the plate.
                far = box(x, y - 12 * unit, *plate, 2.5)
                alpha = .30 * math.exp(-(max(0.0, far + 6 * unit) / (24 * unit)) ** 2)
            if inside > 0:
                down = (y - plate[1]) / (plate[3] - plate[1])
                face = mix(TOP, BOTTOM, down)
                if size > 64:
                    # Light along the upper edge.
                    face = mix(face, (255, 255, 255), .22 * (1 - down) ** 3 * max(0.0, 1 + away / (7 * unit)))
                if size > 32:
                    # Light from the one, on the plate only.
                    glow = max(0.0, box(x, y, *cursors[1][:5]))
                    face = mix(face, UP_BOTTOM, .20 * math.exp(-(glow / (95 * unit)) ** 2))
                for left, top, right, bottom, radius, up in cursors:
                    cover = min(1.0, max(0.0, .5 - box(x, y, left, top, right, bottom, radius)))
                    if cover:
                        t = (y - top) / (bottom - top)
                        face = mix(face, mix(UP_TOP, UP_BOTTOM, t) if up else mix(REST_TOP, REST_BOTTOM, t), cover)
                whole = inside + alpha * (1 - inside)
                color, alpha = tuple(c * inside / whole for c in face), whole
            row += bytes([*(round(c) for c in color), round(alpha * 255)])
        rows.append(bytes(row))
    return png(size, b"".join(rows))


def png(size, raw):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
            + chunk(b"sRGB", b"\0") + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


if __name__ == "__main__":
    folder = sys.argv[1]
    if folder.endswith(".ico"):
        sizes = (16, 32, 48, 64, 256)
        pictures = [draw(it) for it in sizes]
        at = 6 + 16 * len(sizes)
        with open(folder, "wb") as file:
            file.write(struct.pack("<HHH", 0, 1, len(sizes)))
            for size, it in zip(sizes, pictures):
                file.write(struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(it), at))
                at += len(it)
            file.write(b"".join(pictures))
        sys.exit()
    done = {}
    for points in (16, 32, 128, 256, 512):
        for scale in (1, 2):
            size = points * scale
            done[size] = done.get(size) or draw(size)
            with open(f"{folder}/icon_{points}x{points}{'@2x' if scale == 2 else ''}.png", "wb") as file:
                file.write(done[size])
