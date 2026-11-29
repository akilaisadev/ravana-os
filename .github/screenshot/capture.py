#!/usr/bin/env python3
"""Capture the KWin Wayland workspace via org.kde.KWin.ScreenShot2 as PNG."""
import os
import struct
import sys
import zlib
import dbus


def chunk(tag: bytes, body: bytes) -> bytes:
    return (
        struct.pack(">I", len(body))
        + tag
        + body
        + struct.pack(">I", zlib.crc32(tag + body) & 0xFFFFFFFF)
    )


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: capture.py <out.png>", file=sys.stderr)
        return 2
    out = sys.argv[1]
    bus = dbus.SessionBus()
    kwin = bus.get_object("org.kde.KWin", "/org/kde/KWin/ScreenShot2")
    iface = dbus.Interface(kwin, "org.kde.KWin.ScreenShot2")
    r, w = os.pipe()
    meta = iface.CaptureWorkspace(
        {"native-resolution": dbus.Boolean(True)},
        dbus.types.UnixFd(w),
        timeout=30,
    )
    os.close(w)
    chunks = []
    with os.fdopen(r, "rb") as f:
        while True:
            buf = f.read(1 << 20)
            if not buf:
                break
            chunks.append(buf)
    data = b"".join(chunks)
    width = int(meta["width"])
    height = int(meta["height"])
    stride = int(meta["stride"])

    rows = []
    for y in range(height):
        row = data[y * stride : y * stride + width * 4]
        rgb = bytearray(width * 3)
        rgb[0::3] = row[0::4]
        rgb[1::3] = row[1::4]
        rgb[2::3] = row[2::4]
        rows.append(b"\x00" + bytes(rgb))
    raw = b"".join(rows)

    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw, 6))
        + chunk(b"IEND", b"")
    )
    with open(out, "wb") as f:
        f.write(png)
    print(f"saved {out} ({width}x{height})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
