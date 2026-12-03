"""Exercise both documented workflows through their command-line entry points."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[1]


class PosterTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)

    def command(self, script, *args, check=True):
        return subprocess.run([sys.executable, str(ROOT / "scripts" / script), *map(str, args)],
                              cwd=self.work, capture_output=True, text=True, check=check)

    def test_crop_window(self):
        for size, options, expected in [
            ((600, 300), ["--bias", "1"], [150, 0, 600, 300]),
            ((300, 600), ["--y0", "200"], [0, 200, 300, 400]),
        ]:
            with self.subTest(size=size):
                Image.new("RGB", size).save(self.work / "photo.png")
                result = self.command("make_top.py", "--image", "photo.png", *options)
                self.assertEqual(json.loads(result.stdout)["crop_box"], expected)
        failed = self.command("make_top.py", "--image", "photo.png", "--y0", "401", check=False)
        self.assertNotEqual(failed.returncode, 0)

    def test_composition(self):
        self.command("make_top.py", "--image", ROOT / "examples/demo-source.jpg")
        with Image.open(self.work / "top.png") as top:
            self.assertEqual(top.size, (1536, 1024))
            self.command("compose.py", "--top", "top.png")
            with Image.open(self.work / "poster.png") as poster:
                self.assertEqual(poster.size, (1536, 2048))
                self.assertIsNone(ImageChops.difference(top, poster.crop((0, 0, 1536, 1024))).getbbox())
                bottom = poster.crop((0, 1024, 1536, 2048))
                self.assertIsNotNone(ImageChops.difference(top, bottom).getbbox())
                with Image.open(self.work / "poster_seam.png") as seam:
                    self.assertIsNone(ImageChops.difference(seam, poster.crop((0, 960, 1536, 1088))).getbbox())
                self.command("compose.py", "--top", "top.png", "--out", "repeat.png")
                with Image.open(self.work / "repeat.png") as repeat:
                    self.assertIsNone(ImageChops.difference(poster, repeat).getbbox())
            self.command("compose.py", "--top", "top.png", "--bottom", "top.png",
                         "--dx", "-100", "--dy", "60", "--seed", "9", "--no-clean",
                         "--title", "SHIFTED", "--caption", "FIRST|SECOND", "--side", "",
                         "--title-size", "72", "--title-y", "810", "--cap-y", "860",
                         "--margin", "150", "--out", "shifted.png")
            with Image.open(self.work / "shifted.png") as shifted:
                self.assertIsNone(ImageChops.difference(top, shifted.crop((0, 0, 1536, 1024))).getbbox())
                self.assertIsNotNone(ImageChops.difference(bottom, shifted.crop((0, 1024, 1536, 2048))).getbbox())
            failed = self.command("compose.py", "--top", "top.png", "--bottom",
                                  ROOT / "examples/demo-source.jpg", check=False)
            self.assertNotEqual(failed.returncode, 0)
            self.assertIn("expected 1536x1024", failed.stderr)


if __name__ == "__main__":
    unittest.main()
