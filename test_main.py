import hashlib
import struct
import tempfile
import unittest
import zlib
from pathlib import Path

import main


def read_png(path):
    data = Path(path).read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    pos = 8
    width = height = None
    idat = b""
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos : pos + 4])
        kind = data[pos + 4 : pos + 8]
        chunk = data[pos + 8 : pos + 8 + length]
        if kind == b"IHDR":
            width, height, depth, colour = struct.unpack(">IIBB", chunk[:10])
            assert (depth, colour) == (8, 2)
        elif kind == b"IDAT":
            idat += chunk
        pos += 12 + length
    raw = zlib.decompress(idat)
    stride = 1 + width * 3
    assert len(raw) == stride * height
    pixels = bytearray()
    for y in range(height):
        assert raw[y * stride] == 0
        pixels += raw[y * stride + 1 : (y + 1) * stride]
    return data, width, height, bytes(pixels)


class PatchTest(unittest.TestCase):
    def render(self, tmp, name="entry.png"):
        out = Path(tmp) / name
        main.render(out)
        return out

    def test_gate_format_and_size(self):
        with tempfile.TemporaryDirectory() as tmp:
            data, w, h, _ = read_png(self.render(tmp))
            self.assertEqual((w, h), (1024, 1024))
            self.assertLessEqual(len(data), 1024 * 1024)

    def test_deterministic(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = self.render(tmp, "a.png").read_bytes()
            b = self.render(tmp, "b.png").read_bytes()
            self.assertEqual(hashlib.sha256(a).hexdigest(), hashlib.sha256(b).hexdigest())

    def test_lettering_spelling(self):
        self.assertEqual(main.TOP_TEXT, "NIGHT SHIFT")
        self.assertEqual(main.BOTTOM_TEXT, "OPERATOR")
        self.assertEqual(main.PLATE_TEXT, "03:00")
        for ch in main.TOP_TEXT + main.BOTTOM_TEXT + main.PLATE_TEXT:
            if ch != " ":
                self.assertIn(ch, main.GLYPHS)

    def test_palette_and_contrast(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, _, _, px = read_png(self.render(tmp))
            colours = {tuple(px[i : i + 3]) for i in range(0, len(px), 3 * 997)}
            # sampled colours stay in a tight screen-print family
            self.assertLess(len(colours), 220)
            for name in ("ink", "cream", "vermilion", "amber", "teal"):
                self.assertIn(main.PALETTE[name], {tuple(px[i : i + 3]) for i in range(0, len(px), 3)})

    def test_patch_fills_frame_and_centre_is_visor(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, _, _, px = read_png(self.render(tmp))

            def at(x, y):
                i = (y * 1024 + x) * 3
                return tuple(px[i : i + 3])

            self.assertEqual(at(512, 512), main.PALETTE["ink"])  # visor centre
            self.assertEqual(at(512, 60), main.PALETTE["ink"])  # outer patch band
            self.assertEqual(at(20, 20), main.PALETTE["paper"])  # card corner
            self.assertEqual(at(512, 122), main.PALETTE["vermilion"])  # text ring top area offset below stitch


if __name__ == "__main__":
    unittest.main()
