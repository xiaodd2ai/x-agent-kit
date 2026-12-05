"""Tests for scripts/render.py's crop. No Chrome needed: the PNGs are built by hand.

    python3 -m unittest discover -s tests
"""
import contextlib
import importlib.util
import io
import struct
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "render.py"
SIG = b"\x89PNG\r\n\x1a\n"


def load():
    spec = importlib.util.spec_from_file_location("render", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def chunk(kind, body):
    return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))


def write_png(path, width, scanlines, interlace=0):
    """8-bit RGB. Each scanline is (filter type, filtered bytes)."""
    ihdr = struct.pack(">IIBBBBB", width, len(scanlines), 8, 2, 0, 0, interlace)
    raw = b"".join(bytes([f]) + row for f, row in scanlines)
    half = len(zlib.compress(raw)) // 2
    packed = zlib.compress(raw)
    path.write_bytes(SIG + chunk(b"IHDR", ihdr) + chunk(b"pHYs", struct.pack(">IIB", 5669, 5669, 1))
                     + chunk(b"IDAT", packed[:half]) + chunk(b"IDAT", packed[half:]) + chunk(b"IEND", b""))


def read_png(path):
    """-> (width, height, chunk kinds, pixel rows). Understands filter 0 (None) and 2 (Up)."""
    data, pos, chunks = path.read_bytes(), 8, []
    while pos < len(data):
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + length]
        assert struct.unpack(">I", data[pos + 8 + length:pos + 12 + length])[0] == zlib.crc32(kind + body)
        chunks.append((kind, body))
        pos += 12 + length
    width, height = struct.unpack(">II", chunks[0][1][:8])
    raw = zlib.decompress(b"".join(b for k, b in chunks if k == b"IDAT"))
    stride, rows, prev = 1 + width * 3, [], bytes(width * 3)
    for i in range(height):
        line = raw[i * stride:(i + 1) * stride]
        row = line[1:] if line[0] == 0 else bytes((a + b) & 255 for a, b in zip(line[1:], prev))
        rows.append(row)
        prev = row
    assert len(raw) == stride * height
    return width, height, [k for k, _ in chunks], rows


class CropTop(unittest.TestCase):
    def setUp(self):
        self.r = load()
        self.tmp = tempfile.TemporaryDirectory()
        self.png = Path(self.tmp.name) / "shot.png"
        # 2 px wide, 4 rows. Rows 1 and 3 are stored as differences from the row above (filter 2).
        self.pixels = [bytes([10, 20, 30, 40, 50, 60]), bytes([11, 22, 33, 44, 55, 66]),
                       bytes([200, 0, 0, 0, 200, 0]), bytes([201, 1, 1, 1, 201, 1])]
        up = lambda cur, prev: bytes((a - b) & 255 for a, b in zip(cur, prev))
        write_png(self.png, 2, [(0, self.pixels[0]), (2, up(self.pixels[1], self.pixels[0])),
                                (0, self.pixels[2]), (2, up(self.pixels[3], self.pixels[2]))])

    def tearDown(self):
        self.tmp.cleanup()

    def test_keeps_the_top_rows(self):
        self.r.crop_top(self.png, 2, 2)
        width, height, kinds, rows = read_png(self.png)
        self.assertEqual((width, height), (2, 2))
        self.assertEqual(rows, self.pixels[:2])                  # the top of the page, not its middle
        self.assertEqual(kinds, [b"IHDR", b"pHYs", b"IDAT", b"IEND"])

    def test_full_height_is_unchanged(self):
        self.r.crop_top(self.png, 2, 4)
        self.assertEqual(read_png(self.png)[3], self.pixels)

    def test_refuses_what_it_cannot_crop(self):
        before = self.png.read_bytes()
        for w, h in ((3, 2), (2, 5)):                            # wrong width, taller than the shot
            with self.assertRaises(ValueError):
                self.r.crop_top(self.png, w, h)
        write_png(self.png, 2, [(0, self.pixels[0])] * 4, interlace=1)
        with self.assertRaises(ValueError):
            self.r.crop_top(self.png, 2, 2)
        self.png.write_bytes(before)
        self.assertEqual(read_png(self.png)[1], 4)

    def test_crop_without_pillow_uses_it(self):
        saved = sys.modules.get("PIL", ...)
        sys.modules["PIL"] = None                                # makes `from PIL import Image` fail
        try:
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.r.crop(self.png, 2, 3)
        finally:
            if saved is ...:
                del sys.modules["PIL"]
            else:
                sys.modules["PIL"] = saved
        self.assertEqual(out.getvalue(), "")
        self.assertEqual(read_png(self.png)[3], self.pixels[:3])


if __name__ == "__main__":
    unittest.main()
